"""Analise imparcial de cada projeto votado, feita por modelo de linguagem SO com o documento oficial.

- Entrada: texto do projeto (PDF do site da Camara) ou, se o PDF e imagem, so a ementa da pauta.
- Votos e nomes NAO entram: a analise e do conteudo, nunca de quem votou.
- Prompt publico em prompts/analise.md.
- Cada ponto de atencao traz um trecho literal; trecho que nao existe no documento derruba o ponto.
- Cache por materia + hash do documento + versao do prompt: so chama o modelo de novo se o texto mudar.

Backend: Claude (ANTHROPIC_API_KEY) se existir; senao Gemini no plano gratuito (GEMINI_API_KEY).
O modelo que efetivamente gerou fica gravado e aparece no post.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

from . import legisoft as LS
from .textclean import flat, normalize, strip_accents

RAIZ = Path(__file__).resolve().parent.parent
TIPOS_ANALISADOS = ("PL", "PLC", "PR", "PDL", "PELOM", "VETO")
NATUREZAS = {"homenagem_ou_data", "politica_publica", "orcamento_financas", "organizacao_administrativa",
             "tributos", "funcionamento_da_camara", "outro"}
MAX_DOC = 14000
# arquivo sem ano no nome dentro da pasta do ano: ".../arquivos/2025/PL.%20146.pdf"
RE_URL_PROJ_PASTA = re.compile(r"/arquivos/(\d{4})/(PLC|PL|PR|PDL|PELOM)(?:%20|[ _\-.])*(?:n(?:o|º|°|deg)?(?:%20|[ _\-.])+)?0*(\d{1,4})\.pdf$", re.I)
RE_URL_PROJ = re.compile(r"/(PLC|PL|PR|PDL|PELOM)(?:%20|[ _\-.])*(?:n(?:o|º|°|deg)?(?:%20|[ _\-.])+)?0*(\d{1,4})[.\-_](\d{4})", re.I)
RE_VETO_TIT = re.compile(r"VETO (INTEGRAL|PARCIAL|TOTAL) AO PROJETO DE LEI N\S?\s*0*(\d{1,4})/(\d{4})", re.I)
RE_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _prompt() -> tuple[str, str]:
    txt = (RAIZ / "prompts" / "analise.md").read_text("utf-8")
    corpo = txt.split("\n---\n", 1)[1].strip()
    return corpo, hashlib.sha256(corpo.encode()).hexdigest()[:10]


def _n(t: str) -> str:
    """Normaliza pra conferir trecho literal: sem acento, minusculo, so letras/digitos."""
    t = strip_accents(t or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


# ---------------------------------------------------------------- documento oficial

def documento(dados: Path, tipo: str, numero: str, ano: str | None, ementa: str | None) -> dict:
    """Acha o PDF da materia no indice; devolve {texto, fonte, url, so_ementa}."""
    dados = Path(dados)
    achado = _pdf_da_materia(dados, tipo, numero, ano)
    if achado and RE_SHA256.match(achado.get("sha256") or ""):
        for arq, fonte in ((f"{achado['sha256']}.txt", "texto integral do projeto publicado no site da Camara"),
                           (f"{achado['sha256']}.ocr.txt", "texto integral do projeto (transcricao automatica do PDF escaneado)")):
            p = dados / "texto" / arq
            if p.exists() and (arq.endswith(".ocr.txt") or not achado.get("precisa_ocr")):
                t = flat(normalize(p.read_text("utf-8")))
                # PDF publicado no lugar errado (planta de obra no PR 3/2026) ou so a justificativa: sem "Art. 1"
                # nao e o texto do projeto, e o modelo acabaria explicando pela ementa como se tivesse lido
                if len(t) > 300 and re.search(r"(?i)\bArt(igo)?\.?\s*1\s*[ºo°]?", t):
                    return {"texto": t[:MAX_DOC], "fonte": fonte, "url": achado["url"], "so_ementa": False}
    if not ementa:
        return {}
    return {"texto": ementa, "fonte": "somente a ementa publicada na pauta (o PDF do projeto e imagem escaneada)",
            "url": achado["url"] if achado else None, "so_ementa": True}


# ---------------------------------------------------------------- OCR do PDF escaneado

PROMPT_OCR = ("Transcreva literalmente todo o texto deste documento oficial, na ordem, sem resumir, "
              "sem corrigir e sem comentar. Ignore carimbos e assinaturas. Responda so com o texto.")
# Autoria: o OCR normal ignora assinaturas e as vezes leva junto o nome impresso embaixo delas
PROMPT_OCR_ASSINATURAS = ("Transcreva literalmente apenas o bloco de assinaturas do fim deste documento oficial: "
                          "os nomes impressos, apelidos, cargos (Vereador, Presidente, Secretario, Prefeito) e partidos, "
                          "uma informacao por linha, na ordem em que aparecem. Nao transcreva a rubrica manuscrita. "
                          "Se nao houver nome impresso, responda SEM ASSINATURA.")
# Resumo de sessao: o parser le a lista de presenca como uma linha "NOME STATUS" por vereador.
# Tabela com barras ou nome e status em linhas separadas fazem o parser nao achar a lista.
PROMPT_OCR_RESUMO = (PROMPT_OCR + " Na lista de presenca dos vereadores, escreva uma linha por vereador no formato "
                     "NOME STATUS (por exemplo: EDSON MENEZES MOTA SIM, ou JAIR FERREIRA LUCAS JUSTIFICADA), sem tabela, "
                     "sem barras verticais e sem cabecalho de coluna.")
MAX_PDF = 15 * 1024 * 1024


def transcrever_pdf(dados: Path, url: str, sha: str, http=None, prompt: str = PROMPT_OCR,
                    sufixo: str = ".ocr.txt", minimo: int = 300) -> bool:
    """PDF escaneado -> data/texto/<sha><sufixo> via Gemini (uma vez por documento)."""
    import base64

    import requests

    from .cabecalho import GEMINI, _modelos_gemini

    if not RE_SHA256.match(sha or ""):
        raise ValueError(f"sha256 invalido: {sha!r}")
    if urlparse(url or "").hostname != LS.HOST:
        raise ValueError(f"URL de PDF fora do dominio da Camara: {url!r}")
    texto_dir = (Path(dados) / "texto").resolve()
    if sufixo not in (".ocr.txt", ".assin.txt"):
        raise ValueError(f"sufixo invalido: {sufixo!r}")
    destino = (texto_dir / f"{sha}{sufixo}").resolve()
    if not destino.is_relative_to(texto_dir):
        raise ValueError(f"caminho invalido: {destino}")
    if destino.exists() or not os.environ.get("GEMINI_API_KEY"):
        return destino.exists()
    http = http or requests
    cab = {"User-Agent": "monitor-camara-cubatao"}
    if LS.eh_documento(url):  # site novo: o PDF tem endereco temporario, lido da pagina do documento
        pagina = http.get(url, timeout=120, headers=cab)
        pagina.raise_for_status()
        url = LS.link_pdf(pagina.text)
        if not url:
            return False
    pdf = http.get(url, timeout=120, headers=cab)
    pdf.raise_for_status()
    url_final = getattr(pdf, "url", None)
    if url_final and urlparse(str(url_final)).hostname not in LS.HOSTS:
        raise ValueError(f"Redirecionamento externo bloqueado em transcrever_pdf: {LS.sem_token(url_final)!r}")
    if pdf.content[:1024].find(b"%PDF") < 0:
        return False  # endereco antigo hoje entrega uma pagina, nao o PDF
    if len(pdf.content) > MAX_PDF:
        return False
    chave = os.environ["GEMINI_API_KEY"]
    corpo = {"contents": [{"parts": [{"text": prompt},
                                     {"inline_data": {"mime_type": "application/pdf",
                                                      "data": base64.b64encode(pdf.content).decode()}}]}],
             "generationConfig": {"temperature": 0}}
    for modelo in _modelos_gemini(chave, http)[:3]:
        r = http.post(f"{GEMINI}/models/{modelo}:generateContent", headers={"x-goog-api-key": chave},
                      json=corpo, timeout=300)
        if r.status_code == 200:
            try:
                t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
            except Exception:  # noqa: BLE001
                continue
            if len(t) > minimo:
                destino.write_text(t, "utf-8")
                return True
    return False


def transcrever_resumos(dados: Path, http=None) -> dict:
    """Resumos de sessao escaneados -> data/texto/<sha>.ocr.txt. Comando manual (python -m camara ocr-resumos).

    O resultado NAO entra no site sozinho: uma pessoa confere o .ocr.txt contra o PDF e so entao commita.
    """
    dados = Path(dados)
    indice = json.loads((dados / "indice.json").read_text("utf-8"))
    rel = {"transcritos": [], "ja_existiam": [], "falhas": []}
    for m in indice.values():
        if m["secao"] != "resumo" or not m.get("precisa_ocr"):
            continue
        existia = (dados / "texto" / f"{m['sha256']}.ocr.txt").exists()
        try:
            ok = transcrever_pdf(dados, m["url"], m["sha256"], http, prompt=PROMPT_OCR_RESUMO)
        except Exception as e:  # noqa: BLE001
            rel["falhas"].append(f"{m['titulo']}: {e!r}"[:200])
            continue
        (rel["ja_existiam"] if existia else rel["transcritos"] if ok else rel["falhas"]).append(m["titulo"])
    return rel


def _pdf_da_materia(dados: Path, tipo: str, numero: str, ano: str | None) -> dict | None:
    idx = json.loads((Path(dados) / "indice.json").read_text("utf-8"))
    for m in idx.values():
        if m["secao"] != "projetos":
            continue
        if tipo == "VETO":
            mv = RE_VETO_TIT.search(m.get("titulo") or "")
            if mv and mv.group(2) == numero and (not ano or mv.group(3) == ano):
                return m
        elif (mu := url_projeto(m["url"])) and mu[0] == tipo and str(int(mu[1])) == str(int(numero)) \
                and (not ano or mu[2] == ano) and not re.search(r"(?i)of[íi]cio|of\._", m["url"]):
            return m
    return None


# ---------------------------------------------------------------- modelos

def _gemini(prompt: str, http) -> tuple[str, str]:
    from .cabecalho import GEMINI, _modelos_gemini

    chave = os.environ["GEMINI_API_KEY"]
    corpo = {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json"}}
    erros = []
    for modelo in _modelos_gemini(chave, http)[:5]:
        r = http.post(f"{GEMINI}/models/{modelo}:generateContent", headers={"x-goog-api-key": chave},
                      json=corpo, timeout=180)
        if r.status_code != 200:
            erros.append(f"{modelo}: HTTP {r.status_code}")
            continue
        try:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"], f"Gemini ({modelo})"
        except Exception:  # noqa: BLE001
            erros.append(f"{modelo}: sem texto")
    raise RuntimeError("Gemini: " + " | ".join(erros))


def _claude(prompt: str, http) -> tuple[str, str]:
    modelo = os.environ.get("MODELO_CLAUDE", "claude-haiku-5-5")
    r = http.post("https://api.anthropic.com/v1/messages", timeout=180, json={
        "model": modelo, "max_tokens": 1500, "temperature": 0.2,
        "messages": [{"role": "user", "content": prompt}]},
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"]), f"Claude ({modelo})"


def gerar(prompt: str, http=None) -> tuple[str, str]:
    import requests

    http = http or requests
    if os.environ.get("ANTHROPIC_API_KEY"):
        return _claude(prompt, http)
    if os.environ.get("GEMINI_API_KEY"):
        return _gemini(prompt, http)
    raise RuntimeError("sem ANTHROPIC_API_KEY nem GEMINI_API_KEY")


# ---------------------------------------------------------------- conferencia da saida

def _json(texto: str) -> dict:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    return json.loads(t[t.find("{"): t.rfind("}") + 1])


def conferir(saida: dict, doc: dict) -> dict:
    """Mantem so o formato esperado; derruba ponto cujo trecho nao esta no documento."""
    base = _n(doc["texto"])
    out = {
        "resumo": str(saida.get("resumo") or "").strip(),
        "o_que_muda": [str(x).strip() for x in (saida.get("o_que_muda") or []) if str(x).strip()][:10],
        "quem_e_afetado": str(saida.get("quem_e_afetado") or "").strip(),
        "de_onde_sai_o_dinheiro": str(saida.get("de_onde_sai_o_dinheiro") or "").strip(),
        "o_que_falta_definir": [str(x).strip() for x in (saida.get("o_que_falta_definir") or []) if str(x).strip()][:5],
        "palavras_dificeis": [{"termo": str(p.get("termo") or "").strip(), "explicacao": str(p.get("explicacao") or "").strip()}
                              for p in (saida.get("palavras_dificeis") or []) if isinstance(p, dict)
                              and str(p.get("termo") or "").strip() and str(p.get("explicacao") or "").strip()][:6],
        "justificativa_do_autor": str(saida.get("justificativa_do_autor") or "").strip(),
        "natureza": saida.get("natureza") if saida.get("natureza") in NATUREZAS else "outro",
        "limitacoes": str(saida.get("limitacoes") or "").strip(),
        "pontos_de_atencao": [], "pontos_descartados": [],
    }
    for p in saida.get("pontos_de_atencao") or []:
        ponto, trecho = str(p.get("ponto") or "").strip(), str(p.get("trecho") or "").strip()
        if not ponto:
            continue
        tn = _n(trecho)
        if trecho and len(tn) >= 12 and tn in base:
            out["pontos_de_atencao"].append({"ponto": ponto, "trecho": trecho})
        elif not trecho and _n(ponto).startswith("o texto nao") and not doc["so_ementa"]:
            out["pontos_de_atencao"].append({"ponto": ponto, "trecho": ""})  # ausencia: so vale com texto integral
        else:
            out["pontos_descartados"].append({"ponto": ponto, "trecho": trecho, "motivo": "trecho nao encontrado no documento"})
    out["pontos_de_atencao"] = out["pontos_de_atencao"][:8]
    if doc["so_ementa"]:
        out["justificativa_do_autor"] = ""
        out["limitacoes"] = out["limitacoes"] or "Analise feita so com a ementa: o texto integral do projeto esta em PDF escaneado."
    if not out["resumo"]:
        raise ValueError("modelo nao devolveu resumo")
    return out


# ---------------------------------------------------------------- orquestracao

def chave_materia(tipo: str, numero: str, ano: str | None) -> str:
    if not re.match(r"^[A-Z]{2,10}$", str(tipo or "")):
        raise ValueError(f"tipo invalido: {tipo!r}")
    ano_limpo = re.sub(r"[^0-9]", "", str(ano or ""))[:4] or "sem-ano"
    return f"{tipo}-{int(numero):03d}-{ano_limpo}"


def url_projeto(url: str) -> tuple[str, str, str] | None:
    """Endereco de um projeto (site novo ou antigo) -> (tipo, numero, ano)."""
    if novo := LS.projeto_da_url(url):
        return novo
    if mu := RE_URL_PROJ.search(url):
        return mu.group(1).upper(), mu.group(2), mu.group(3)
    if mp := RE_URL_PROJ_PASTA.search(url):
        return mp.group(2).upper(), mp.group(3), mp.group(1)
    return None


def transcrever_projetos(dados: Path, slugs_sem_autor: set[str], limite: int = 20, max_paginas: int = 40,
                         pausa: float = 4.0, http=None) -> dict:
    """PDFs escaneados de projetos sem autoria identificada -> .ocr.txt (a assinatura so aparece no texto).
    Uma chamada de OCR por documento, uma vez so (o .ocr.txt fica em cache)."""
    import time

    dados = Path(dados)
    idx = json.loads((dados / "indice.json").read_text("utf-8"))
    rel = {"transcritos": 0, "erros": [], "pendentes": 0}
    for meta in idx.values():
        tna = url_projeto(meta.get("url") or "")
        if meta.get("secao") != "projetos" or not meta.get("precisa_ocr") or not tna:
            continue
        sl = f"{tna[0].lower()}-{int(tna[1])}-{tna[2]}"
        sha = str(meta.get("sha256") or "")
        if sl not in slugs_sem_autor or (meta.get("paginas") or 0) > max_paginas:
            continue
        # ja transcrito e mesmo assim sem autor: le so o bloco de assinaturas (nome impresso sob a rubrica)
        so_assin = (dados / "texto" / f"{sha}.ocr.txt").exists()
        if so_assin and (dados / "texto" / f"{sha}.assin.txt").exists():
            continue
        if rel["transcritos"] >= limite:
            rel["pendentes"] += 1
            continue
        try:
            kw = {"prompt": PROMPT_OCR_ASSINATURAS, "sufixo": ".assin.txt", "minimo": 5} if so_assin else {}
            if transcrever_pdf(dados, meta["url"], sha, http=http, **kw):
                rel["transcritos"] += 1
                time.sleep(pausa)
        except Exception as e:  # noqa: BLE001 - um PDF ruim nao derruba a rodada
            rel["erros"].append(f"{sl}: {e}")
    print(f"  ocr de projetos sem autoria: {rel['transcritos']} transcrito(s), {rel['pendentes']} para a proxima rodada,"
          f" {len(rel['erros'])} erro(s)")
    return rel


def leis_publicadas(dados: Path) -> dict[str, dict]:
    """{chave da materia: {"numero", "texto"}} para os projetos que ja viraram lei e cujo texto esta em data/diario.
    A analise usa o texto da LEI (o que vale, depois das emendas); o projeto original fica so para a justificativa."""
    from . import site  # import tardio: site importa este modulo

    out = {}
    pasta = (Path(dados) / "diario").resolve()
    for m in site.montar(dados).materias.values():
        lei = m.get("lei") or {}
        mid = re.search(r"[?&]id=(\d+)", lei.get("url") or "")
        if not (mid and m.get("numero") and m.get("ano")):
            continue
        arq = (pasta / f"{mid.group(1)}.json").resolve()
        if arq.is_relative_to(pasta) and arq.exists():
            pub = json.loads(arq.read_text("utf-8"))
            texto = flat(normalize(f"{pub.get('titulo') or ''}\n{pub.get('texto') or ''}"))
            if len(texto) > 400:
                out[chave_materia(m["tipo"], m["numero"], m["ano"])] = {"numero": lei.get("numero"), "texto": texto}
    return out


def com_lei(doc: dict, lei: dict | None) -> dict:
    """Junta o texto da lei (primeiro, e e o que vale) ao documento do projeto."""
    if not lei:
        return doc
    if not doc or doc.get("so_ementa"):  # projeto sem PDF legivel, mas a lei esta publicada: explica pela lei
        return {"texto": f"TEXTO DA LEI {lei['numero']} (Diario Oficial): {lei['texto'][:MAX_DOC]}", "so_ementa": False,
                "fonte": "texto da lei publicada no Diario Oficial", "url": (doc or {}).get("url")}
    cab = (f"ATENCAO: este projeto ja virou a Lei {lei['numero']}. O TEXTO DA LEI abaixo e o que vale; quando ele diferir "
           "do projeto original (datas, valores, artigos mudados por emenda), use o da lei. Use o PROJETO ORIGINAL "
           "apenas para a justificativa do autor.")
    t_lei = lei["texto"][: MAX_DOC * 2 // 3]
    texto = f"{cab} === TEXTO DA LEI {lei['numero']} (Diario Oficial) === {t_lei} === PROJETO ORIGINAL E JUSTIFICATIVA === {doc['texto']}"
    return {**doc, "texto": texto[: MAX_DOC + len(cab) + 200],
            "fonte": "texto da lei publicada no Diario Oficial e texto original do projeto"}


def analisar_tudo(dados: Path, limite: int = 15, limite_ocr: int = 10, pausa: float = 4.0, http=None) -> dict:
    """Analisa as materias votadas que aparecem no consolidado e ainda nao tem analise valida."""
    dados = Path(dados)
    pasta = (dados / "analises").resolve()
    pasta.mkdir(exist_ok=True)
    corpo, versao = _prompt()
    rel = {"novas": 0, "em_cache": 0, "sem_documento": 0, "ocr": 0, "erros": []}
    vistas = set()
    try:
        leis = leis_publicadas(dados)
    except Exception as e:  # noqa: BLE001 - sem o vinculo com a lei a analise segue so com o projeto
        print(f"  ! leis publicadas: {e!r}"[:200])
        leis = {}

    def candidatos():
        # 1) votadas (consolidado), mais recentes primeiro; 2) qualquer projeto publicado no site da Camara
        for arq in sorted((dados / "consolidado").glob("*.json"), reverse=True):
            for m in json.loads(arq.read_text("utf-8"))["materias"]:
                if m.get("votacoes"):
                    yield m
        idx = json.loads((dados / "indice.json").read_text("utf-8"))
        for meta in sorted(idx.values(), key=lambda x: x.get("baixado_em") or "", reverse=True):
            tna = url_projeto(meta.get("url") or "") if meta.get("secao") == "projetos" else None
            if tna and not re.search(r"(?i)of[íi]cio|of\._|veto", meta.get("url") or ""):
                yield {"tipo": tna[0], "numero": str(int(tna[1])), "ano": tna[2], "assunto": meta.get("titulo"),
                       "autoria": None, "votacoes": []}

    for m in candidatos():
            if m["tipo"] not in TIPOS_ANALISADOS or m["tipo"] == "VETO" or not m.get("numero"):
                continue  # vetos: analisar_vetos(), com prompt proprio
            k = chave_materia(m["tipo"], m["numero"], m.get("ano"))
            if k in vistas:
                continue
            vistas.add(k)
            pdf = _pdf_da_materia(dados, m["tipo"], m["numero"], m.get("ano"))
            if pdf and pdf.get("precisa_ocr") and rel["ocr"] < limite_ocr:
                try:
                    if transcrever_pdf(dados, pdf["url"], pdf["sha256"], http):
                        rel["ocr"] += 1
                        time.sleep(pausa)
                except Exception as e:  # noqa: BLE001
                    rel["erros"].append(f"ocr {k}: {e!r}"[:200])
            doc = com_lei(documento(dados, m["tipo"], m["numero"], m.get("ano"), m.get("assunto")), leis.get(k))
            if not doc or doc["so_ementa"]:
                # so a ementa (PDF escaneado sem transcricao ainda): nao analisa; a ementa da pauta as vezes
                # vem cortada (PL 79/2026: "REGULAMENTADOS PELA CVM") e o modelo teria que adivinhar
                rel["sem_documento"] += 1
                continue
            h = hashlib.sha256(doc["texto"].encode()).hexdigest()[:16]
            saida = (pasta / f"{k}.json").resolve()
            if not saida.is_relative_to(pasta):
                continue
            if saida.exists():
                antigo = json.loads(saida.read_text("utf-8"))
                if antigo.get("hash_documento") == h and antigo.get("versao_prompt") == versao:
                    rel["em_cache"] += 1
                    continue
            if rel["novas"] >= limite:
                continue
            bloco_doc = (
                "<documento_oficial>\n"
                f"{m['tipo']} {m['numero']}/{m.get('ano') or ''} - Autoria: {m.get('autoria') or 'nao informada'}\n"
                f"Ementa: {m.get('assunto') or ''}\n\n{doc['texto']}\n"
                "</documento_oficial>"
            )
            prompt = corpo.replace("{fonte}", doc["fonte"]).replace("{documento}", bloco_doc)
            try:
                if rel["novas"]:
                    time.sleep(pausa)
                texto, modelo = gerar(prompt, http)
                res = conferir(_json(texto), doc)
            except Exception as e:  # noqa: BLE001
                rel["erros"].append(f"{k}: {e!r}"[:200])
                print(f"  ! analise {k}: {e!r}"[:200])
                continue
            saida.write_text(json.dumps({
                "materia": {"tipo": m["tipo"], "numero": m["numero"], "ano": m.get("ano"),
                            "autoria": m.get("autoria"), "ementa": m.get("assunto")},
                "documento": {"fonte": doc["fonte"], "url": doc["url"], "so_ementa": doc["so_ementa"]},
                "analise": res, "modelo": modelo, "versao_prompt": versao, "hash_documento": h,
                "gerado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }, ensure_ascii=False, indent=1), "utf-8")
            rel["novas"] += 1
            print(f"  analise: {k} ({modelo}); {len(res['pontos_descartados'])} ponto(s) descartado(s)")
    print(f"  analises: {rel['novas']} nova(s), {rel['em_cache']} em cache, {rel['sem_documento']} sem documento, "
          f"{rel['ocr']} PDF(s) transcrito(s), {len(rel['erros'])} erro(s)")
    return rel


def carregar(dados: Path, tipo: str, numero: str, ano: str | None) -> dict | None:
    if tipo not in TIPOS_ANALISADOS:  # ex.: RQ (requerimento) nao tem analise; chave_materia segue recusando tipo estranho
        return None
    pasta = (Path(dados) / "analises").resolve()
    p = (pasta / f"{chave_materia(tipo, numero, ano)}.json").resolve()
    if not p.is_relative_to(pasta):
        raise ValueError(f"caminho de analise invalido: {p}")
    return json.loads(p.read_text("utf-8")) if p.exists() else None


# ---------------------------------------------------------------- oficios de veto

FUNDAMENTOS = {"competencia_ou_iniciativa", "inconstitucionalidade", "custo_ou_orcamento", "interesse_publico",
               "tecnica_ou_redacao", "outro"}


def _prompt_veto() -> tuple[str, str]:
    txt = (RAIZ / "prompts" / "veto.md").read_text("utf-8")
    corpo = txt.split("\n---\n", 1)[1].strip()
    return corpo, hashlib.sha256(corpo.encode()).hexdigest()[:10]


def conferir_veto(saida: dict, texto: str) -> dict:
    base = _n(texto)
    out = {
        "resumo": str(saida.get("resumo") or "").strip(),
        "o_que_foi_vetado": [str(x).strip() for x in (saida.get("o_que_foi_vetado") or []) if str(x).strip()][:6],
        "fundamento": saida.get("fundamento") if saida.get("fundamento") in FUNDAMENTOS else "outro",
        "limitacoes": str(saida.get("limitacoes") or "").strip(),
        "razoes": [], "razoes_descartadas": [],
    }
    for r in saida.get("razoes") or []:
        razao, trecho = str(r.get("razao") or "").strip(), str(r.get("trecho") or "").strip()
        if razao and trecho and _n(trecho) and _n(trecho) in base:
            out["razoes"].append({"razao": razao, "trecho": trecho})
        elif razao:
            out["razoes_descartadas"].append({"razao": razao, "trecho": trecho, "motivo": "trecho nao encontrado no oficio"})
    out["razoes"] = out["razoes"][:5]
    if not out["resumo"]:
        raise ValueError("modelo nao devolveu resumo do veto")
    return out


def analisar_vetos(dados: Path, oficios: list[dict], pausa: float = 4.0, http=None) -> dict:
    """Todo oficio de veto, votado ou nao: transcreve se for escaneado e le as razoes do prefeito.
    Grava data/analises/VETO-<num>-<ano>.json (num/ano do projeto vetado)."""
    from .vetos import texto_doc

    dados = Path(dados)
    (dados / "analises").mkdir(exist_ok=True)
    corpo, versao = _prompt_veto()
    rel = {"novas": 0, "em_cache": 0, "sem_texto": 0, "ocr": 0, "erros": []}
    for o in oficios:
        k = chave_materia("VETO", o["numero"], o["ano"])
        meta = {"sha256": o["sha256"]}
        if o.get("precisa_ocr") and not (dados / "texto" / f"{o['sha256']}.ocr.txt").exists():
            try:
                if transcrever_pdf(dados, o["url"], o["sha256"], http):
                    rel["ocr"] += 1
                    time.sleep(pausa)
            except Exception as e:  # noqa: BLE001
                rel["erros"].append(f"ocr {k}: {e!r}"[:200])
        texto = flat(normalize(texto_doc(dados, meta)))
        if len(texto) < 300:
            rel["sem_texto"] += 1
            continue
        h = hashlib.sha256(texto.encode()).hexdigest()[:16]
        saida = dados / "analises" / f"{k}.json"
        if saida.exists():
            antigo = json.loads(saida.read_text("utf-8"))
            if antigo.get("tipo_analise") == "veto" and antigo.get("hash_documento") == h and antigo.get("versao_prompt") == versao:
                rel["em_cache"] += 1
                continue
        fonte = "transcricao automatica do PDF escaneado do oficio" if o.get("precisa_ocr") else "texto do oficio publicado no site da Camara"
        prompt = corpo.replace("{fonte}", fonte).replace("{documento}", texto[:MAX_DOC])
        try:
            if rel["novas"]:
                time.sleep(pausa)
            bruto, modelo = gerar(prompt, http)
            res = conferir_veto(_json(bruto), texto)
        except Exception as e:  # noqa: BLE001
            rel["erros"].append(f"{k}: {e!r}"[:200])
            print(f"  ! veto {k}: {e!r}"[:200])
            continue
        saida.write_text(json.dumps({
            "tipo_analise": "veto",
            "materia": {"tipo": "VETO", "numero": o["numero"], "ano": o["ano"], "alcance": o["alcance"]},
            "documento": {"fonte": fonte, "url": o["url"], "oficio": o.get("oficio"), "data_oficio": o.get("data_oficio")},
            "analise": res, "modelo": modelo, "versao_prompt": versao, "hash_documento": h,
            "gerado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }, ensure_ascii=False, indent=1), "utf-8")
        rel["novas"] += 1
    print(f"  vetos: {rel['novas']} lido(s), {rel['em_cache']} em cache, {rel['sem_texto']} sem texto, "
          f"{rel['ocr']} PDF(s) transcrito(s), {len(rel['erros'])} erro(s)")
    return rel
