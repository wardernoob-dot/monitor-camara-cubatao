"""Coletor: le as listagens do site da Camara, baixa PDFs novos e extrai o texto.

A estrutura do site (Legisoft) fica em legisoft.py. Educacao com o servidor: User-Agent identificado,
1 requisicao por vez com intervalo, e so baixa o que ainda nao esta no indice.
"""
from __future__ import annotations

import hashlib
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from . import legisoft as LS

BASE = LS.BASE
USER_AGENT = "monitor-camara-cubatao/0.1 (projeto civico de transparencia; contato no README)"
INTERVALO_S = 1.5
MAX_PDF_BYTES = 25 * 1024 * 1024
MAX_PAGINAS_PDF = 250
MAX_PAGINAS_LISTA = 15      # teto por pasta; na pratica para na primeira pagina sem documento novo
PAGINAS_VETO = 4            # listagem geral (20 por pagina), varrida so atras de oficio de veto


def _bloquear_redirect_externo(r, *args, **kwargs):
    if 300 <= getattr(r, "status_code", 200) < 400 and "location" in getattr(r, "headers", {}):
        if not LS.host_permitido(urljoin(getattr(r, "url", BASE), r.headers["location"])):
            raise ValueError("Redirecionamento externo bloqueado")


class Coletor:
    def __init__(self, pasta_dados: Path, desde: int = 2026, sessao=None, guardar_pdf: bool = False):
        import requests

        self.dados = Path(pasta_dados)
        self.desde = desde
        self.guardar_pdf = guardar_pdf
        self.http = sessao or requests.Session()
        self.http.headers["User-Agent"] = USER_AGENT
        if hasattr(self.http, "hooks") and isinstance(self.http.hooks, dict):
            self.http.hooks.setdefault("response", []).append(_bloquear_redirect_externo)
        self._ultimo = 0.0
        self.captcha = False
        self.secoes_vazias: list[str] = []  # secao que listou 0 documentos: o site mudou ou esta fora do ar
        self.indice_path = self.dados / "indice.json"
        self.indice: dict = json.loads(self.indice_path.read_text("utf-8")) if self.indice_path.exists() else {}
        (self.dados / "texto").mkdir(parents=True, exist_ok=True)
        if guardar_pdf:
            (self.dados / "pdf").mkdir(parents=True, exist_ok=True)

    # ---------- rede ----------
    def _get(self, url: str):
        if self.captcha:
            return None
        if not LS.host_permitido(url):
            raise ValueError(f"URL fora do site da Camara: {LS.sem_token(url)!r}")
        espera = INTERVALO_S - (time.monotonic() - self._ultimo)
        if espera > 0:
            time.sleep(espera)
        for tentativa in range(3):
            try:
                r = self.http.get(url, timeout=60)
                self._ultimo = time.monotonic()
                if getattr(r, "url", None) and not LS.host_permitido(r.url):
                    raise ValueError("Redirecionamento para fora do site da Camara")
                if LS.eh_captcha(getattr(r, "url", None)):
                    self.captcha = True
                    print("  ! a Camara respondeu com captcha; a coleta no site dela para por aqui nesta rodada")
                    return None
                if r.status_code == 200:
                    return r
                if r.status_code in (404, 410):
                    return None
            except Exception as e:  # noqa: BLE001
                if tentativa == 2:
                    print(f"  ! falhou {LS.sem_token(url)}: {LS.sem_token(e)}")
            time.sleep(3 * (tentativa + 1))
        return None

    # ---------- varredura ----------
    def _pagina(self, subtipo: str | None, n: int) -> list[LS.Item]:
        r = self._get(LS.url_listagem(subtipo, n))
        return LS.listar(r.text) if r is not None else []

    def varrer(self, secao: str) -> list[dict]:
        """Documentos da secao que nasceram no site novo. Pasta que nao lista nada entra em secoes_vazias."""
        docs, importados = {}, 0
        for subtipo in LS.SUBTIPOS[secao]:
            for n in range(1, MAX_PAGINAS_LISTA + 1):
                itens = self._pagina(subtipo, n)
                if not itens and n == 1:
                    self.secoes_vazias.append(f"{secao} ({subtipo})")
                novos = [it for it in itens if not it.importado and (it.data or "9999") >= f"{self.desde}-01-01"]
                importados += sum(it.importado for it in itens)
                for it in novos:
                    if titulo := LS.titulo_indice(secao, it):
                        docs.setdefault(it.url, {"url": it.url, "titulo": titulo, "secao": secao})
                if not novos or len(novos) < len(itens):
                    break  # mais novo primeiro: daqui pra baixo e do site antigo ou de ano anterior
        if secao == "projetos":
            for n in range(1, PAGINAS_VETO + 1):
                for it in self._pagina(None, n):
                    if LS.eh_veto(it) and not it.importado:
                        docs.setdefault(it.url, {"url": it.url, "titulo": f"{it.titulo} - {it.descricao}", "secao": secao})
        print(f"  {len(docs)} documentos listados ({importados} do site antigo, ja coletados na epoca)")
        return list(docs.values())

    # ---------- download + texto ----------
    @staticmethod
    def extrair_texto(pdf_bytes: bytes) -> tuple[str, int]:
        import pdfplumber

        paginas = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for pg in pdf.pages[:MAX_PAGINAS_PDF]:
                paginas.append(pg.extract_text() or "")
        return "\f".join(paginas), len(paginas)

    def baixar(self, doc: dict) -> dict | None:
        pagina = self._get(doc["url"])
        url_pdf = LS.link_pdf(pagina.text) if pagina is not None else None
        r = self._get(url_pdf) if url_pdf else None
        if r is None:
            print(f"  ! sem PDF por enquanto: {doc['url']}")
            return None
        try:
            cl = int(r.headers.get("content-length") or 0)
        except ValueError:
            cl = 0
        if cl > MAX_PDF_BYTES or len(r.content) > MAX_PDF_BYTES:
            return None
        if "pdf" not in r.headers.get("content-type", "") and not r.content[:5] == b"%PDF-":
            return None
        return self.registrar(doc, r.content)

    def registrar(self, doc: dict, conteudo: bytes) -> dict:
        """Guarda o texto do PDF e devolve os metadados pro indice (usado tambem pelo importar.py)."""
        sha = hashlib.sha256(conteudo).hexdigest()
        texto, n_pag = self.extrair_texto(conteudo)
        (self.dados / "texto" / f"{sha}.txt").write_text(texto, "utf-8")
        if self.guardar_pdf:
            (self.dados / "pdf" / f"{sha}.pdf").write_bytes(conteudo)
        meta = {
            **doc,
            "sha256": sha,
            "bytes": len(conteudo),
            "paginas": n_pag,
            "precisa_ocr": len(texto.strip()) < 80 * max(n_pag, 1),
            "baixado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        return meta

    def coletar(self, secoes=("resumo", "pauta", "projetos"), refazer=False) -> list[dict]:
        novos = []
        for secao in secoes:
            print(f"> varrendo {secao}...")
            docs = self.varrer(secao)
            if self.captcha:
                self.secoes_vazias = ["captcha"]
                break
            for d in docs:
                if d["url"] in self.indice and not refazer:
                    continue
                meta = self.baixar(d)
                if meta:
                    self.indice[d["url"]] = meta
                    novos.append(meta)
                    print(f"  + {meta['titulo'][:90]}")
                    self.salvar_indice()
        return novos

    def salvar_indice(self):
        self.indice_path.write_text(json.dumps(self.indice, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
