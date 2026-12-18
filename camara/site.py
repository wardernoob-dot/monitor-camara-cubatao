"""Dados do site: monta vereadores, projetos, votacoes e sessoes e exporta docs/data/dados.json.

O front e um app React (frontend/), compilado uma vez em docs/ e servido estatico (GitHub Pages ou
qualquer dominio). Todo dia so o JSON muda; o app le docs/data/dados.json ao abrir.


Paginas:
  /                       inicio: todos os vereadores x todas as votacoes recentes (matriz) + ultimas sessoes
  /vereadores/            quem esta em exercicio e quem ja exerceu em 2026
  /vereadores/<apelido>/  votos, presenca e projetos de autoria
  /projetos/              tudo que foi pautado ou publicado, com situacao e autoria
  /projetos/<pl-92-2026>/ etapas, placar, voto de cada um, analise, lei/veto, documentos
  /sessoes/ e /sessoes/<data>/
  /ranking/               vereadores em exercicio ordenados pelo Indice de Atuacao (0 a 10)
  /partidos/              lista e pagina por partido: posicao da Prefeitura e bancada unida
  /como-funciona/         fontes, metodo, limites

Regra: todo voto mostra de onde veio (painel da transmissao ou resumo oficial).
Sem ranking nem nota por como o vereador votou. A unica ordenacao de vereadores e o Indice de Atuacao
(camara/impacto.py + site.py), que mede atividade registrada e tem o metodo publicado em /como-funciona.
"""
from __future__ import annotations

import json
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path


from . import analise as AN
from . import impacto as IM
from . import pendencias as PD
from . import reportagens as RP
from . import explicacao as EX
from . import validacao as V
from . import vigia as VG
from .textclean import sem_homoglifos
from .nomes import Registro, chave, display
from .painel import LAYOUT_2026
from .posts import APELIDO, ETAPA, NOME_TIPO, frase, lei_num, rotulo_etapa

RAIZ = Path(__file__).resolve().parent.parent
NOME_SITE = "Voto a voto"
CIDADE = "Cubatão"
REPO = "https://github.com/wardernoob-dot/monitor-camara-cubatao"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]
MESES_CURTO = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
FINAIS = ("2a_discussao", "discussao_unica", "redacao_final", "unica")
ANO_INICIO = 2026  # primeiro ano coletado (resumos, pautas, painel)
ACESSORIAS = ("parecer", "parecer_emenda", "emenda", "parecer_comissao")
RE_ACESSORIA = re.compile(r"\s[-–]\s*(Parecer das emendas|Parecer da emenda|Emendas?|Parecer)\s*$", re.I)
APELIDO_EXTRA = {"washington luiz lessa de souza": "Carioca", "maria jaqueline da silva": "Jaque Barbosa", "guilherme amaral belo nogueira": "Guilherme Amaral"}  # Jaque: confirmado pelo responsavel do site
ROTULO = {"SIM": "Sim", "NAO": "Não", "BRANCO": "Não votou", "AUSENTE": "Ausente", "?": "Ilegível"}


def slug(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def _host_ok(u: str | None, host: str) -> bool:
    from urllib.parse import urlparse
    return bool(u) and urlparse(u).hostname == host


def url_segura(u: str | None) -> str | None:
    """Garante que URLs exportadas para o front usam apenas http(s), evitando XSS via javascript:/data:."""
    if not u or not isinstance(u, str):
        return None
    u = u.strip()
    return u if u.startswith(("https://", "http://")) else None


def data_extenso(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def data_curta(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day:02d}/{d.month:02d}"


# =============================================================== montagem dos dados

PREFEITO = "cesar da silva nascimento"  # o site da Camara registra o projeto do prefeito com o nome civil


class Base:
    def __init__(self, dados: Path):
        self.dados = Path(dados)
        self.reg = Registro()
        self.vereadores: dict[str, dict] = {}
        self.materias: dict[str, dict] = {}
        self.dias: list[dict] = []
        self.votacoes: list[dict] = []   # cada votacao nominal (painel ou resumo), em ordem cronologica
        self.presencas: dict[str, dict] = {}  # data -> {vereador: sim/ausente/justificada}
        self.partidos_pdf: dict[str, Counter] = defaultdict(Counter)
        self.cargos: dict[str, Counter] = defaultdict(Counter)  # "presidente"/"vice" -> chave -> ocorrencias
        self.textos: dict[str, str] = {}  # slug da materia -> texto integral do projeto (quando ha)

    # ------------------------------------------------------------ vereadores
    def carregar_vereadores(self):
        v = json.loads((self.dados / "vereadores.json").read_text("utf-8"))
        v = v.get("vereadores", v)
        recentes = set(LAYOUT_2026)
        for k, x in v.items():
            self.reg.adicionar(x["nome"])
            ap = APELIDO.get(k) or APELIDO_EXTRA.get(k)
            self.vereadores[k] = {
                "chave": k, "nome": x["nome"], "apelido": ap, "exibicao": ap or x["nome"],
                "slug": slug(ap or x["nome"]), "partido": x.get("bancada_declarada"),
                "em_exercicio": k in recentes, "presenca": x.get("presenca") or {},
                "votos": [], "projetos": [], "requerimentos": [], "iniciais": iniciais(ap or x["nome"]),
            }
        for s in sorted((self.dados / "sessoes").glob("*.json")):
            j = json.loads(s.read_text("utf-8"))
            self.presencas.setdefault(s.name[:10], {}).update(j.get("presenca") or {})

    def autor(self, autoria: str | None) -> tuple[list[str], str]:
        """Texto de autoria -> (chaves de vereadores, rotulo exibivel)."""
        a = re.sub(r"\s+", " ", autoria or "").strip(" .-")
        if not a:
            return [], "Autoria não identificada"
        ku = chave(a)
        if "prefeit" in ku:
            return [], "Prefeito Municipal"
        if "mesa" in ku:
            return [], "Mesa da Câmara"
        if "tribunal de contas" in ku:
            return [], "Tribunal de Contas do Estado"
        a = re.sub(r"(?i)\s*-?\s*Mo[çc][ãa]o\b.*$", "", a)
        chaves = []
        for parte in re.split(r",| E | e |/", a):
            k, _ = self.reg.resolver(parte)
            if k and k not in chaves:
                chaves.append(k)
        if chaves:
            return chaves, ", ".join(self.vereadores[k]["exibicao"] for k in chaves if k in self.vereadores)
        return [], display(a) if a.isupper() else a

    # ------------------------------------------------------------ projetos
    def materia(self, tipo: str, numero: str | None, ano: str | None) -> dict:
        k = slug(f"{tipo.lower()}-{numero or 'x'}-{ano or 'x'}")
        if k not in self.materias:
            self.materias[k] = {
                "id": k, "slug": k, "tipo": tipo, "numero": numero, "ano": ano, "assunto": None, "autoria_txt": None,
                "autores": [], "autoria": "Autoria não identificada", "pautas": [], "documento": None,
                "eventos": [], "lei": None, "veto": None, "analise": None, "divergencias": [],
            }
        return self.materias[k]

    def carregar_pautas_e_documentos(self):
        idx = json.loads((self.dados / "indice.json").read_text("utf-8"))
        texto_dir = (self.dados / "texto").resolve()
        for meta in idx.values():
            sha = str(meta.get("sha256") or "")
            p = (texto_dir / f"{sha}.txt").resolve() if AN.RE_SHA256.match(sha) else None
            p_ok = bool(p and p.is_relative_to(texto_dir) and p.exists())
            if meta["secao"] == "pauta" and p_ok:
                t = re.sub(r"\s+", " ", p.read_text("utf-8"))
                dt = _data_pauta(t)
                for c in V.candidatos([t]):
                    if c["tipo"] == "VETO":
                        continue
                    m = self.materia(c["tipo"], c["numero"], c["ano"])
                    if not m["assunto"] or len(c["assunto"]) > len(m["assunto"]):
                        m["assunto"] = c["assunto"]
                    m["autoria_txt"] = m["autoria_txt"] or c["autoria"]
                    if dt and dt not in m["pautas"]:
                        m["pautas"].append(dt)
            if meta["secao"] in ("projetos",) and p_ok:
                self._cargos(p.read_text("utf-8"))
            if meta["secao"] == "projetos":
                mu = AN.url_projeto(meta["url"])
                mv = AN.RE_VETO_TIT.search(meta.get("titulo") or "")
                if mv:
                    pass  # oficio de veto: ligar_oficios_de_veto()
                elif mu and not re.search(r"(?i)of[íi]cio|of\._", meta["url"]):
                    m = self.materia(*mu)
                    m["documento"] = meta["url"]
                    if not m["assunto"] and meta.get("titulo") and "MENSAGEM" not in meta["titulo"].upper():
                        m["assunto"] = meta["titulo"]
                    if meta.get("autor"):  # autoria oficial dos Dados Abertos da Camara (importar.py)
                        m["autoria_txt"] = "PREFEITO MUNICIPAL" if chave(meta["autor"]) == PREFEITO else meta["autor"]
                    if not m["autoria_txt"] and (RE_ORCAMENTO.search(m["assunto"] or "") or
                                                 re.search(r"(?i)SEJUR", meta["url"])):
                        m["autoria_txt"] = "PREFEITO MUNICIPAL"
                    if (meta.get("paginas") or 0) <= 40:  # texto do projeto: autoria e faixa de impacto (LOA de 600 pag. fica fora)
                        po = (texto_dir / f"{sha}.ocr.txt").resolve() if AN.RE_SHA256.match(sha) else None
                        txt = (po.read_text("utf-8") if po and po.is_relative_to(texto_dir) and po.exists() else "") \
                            or (p.read_text("utf-8") if p_ok else "")
                        if len(txt.strip()) > 200:
                            self.textos[m["slug"]] = txt
                        pa = (texto_dir / f"{sha}.assin.txt").resolve() if AN.RE_SHA256.match(sha) else None
                        if pa and pa.is_relative_to(texto_dir) and pa.exists():
                            txt += "\n" + pa.read_text("utf-8")  # bloco de assinaturas lido a parte (fica no fecho)
                        if not m["autoria_txt"] and len(txt.strip()) > 200:
                            m["autoria_txt"] = self._autor_do_pdf(txt)
        for m in self.materias.values():
            m["autores"], m["autoria"] = self.autor(m["autoria_txt"])
            m["pautas"].sort()

    def _cargos(self, t: str):
        """'NOME / (apelido) / Presidente da Camara Municipal' em assinaturas e oficios."""
        linhas = [ln.strip(" _\t") for ln in t.splitlines()]
        for i, ln in enumerate(linhas):
            mm = re.match(r"(?i)^(vice[- ]?)?presidente da c[âa]mara", ln)
            if not mm:
                continue
            for j in range(max(0, i - 3), i):
                cand = re.sub(r"(?i)^vereador[a]?\s+|\(cid:\d+\)", "", linhas[j]).strip()
                k = self.reg.resolver(cand, cutoff=0.85)[0] if len(cand) > 6 else None
                if k:
                    self.cargos["vice" if mm.group(1) else "presidente"][k] += 1
                    break

    def _autor_do_pdf(self, t: str) -> str | None:
        if re.search(r"Prefeitura Municipal de Cubat|SECRETARIA MUNICIPAL DE ASSUNTOS JUR", t[:1500], re.I) or \
                re.search(r"(?im)^\s*Prefeito(?: Municipal)?\s*$", t[-2500:]):
            return "PREFEITO MUNICIPAL"
        ap = {chave(n): k for k, n in {**APELIDO, **APELIDO_EXTRA}.items()}
        nomes = []
        for nome, partido in _assinaturas(t):
            nome = re.sub(r"(?<=[a-zà-ü])(?=[A-ZÀ-Ü])", " ", nome)  # "MarcioSilvaNascimento"
            k = ap.get(chave(nome)) or self.reg.resolver(nome, cutoff=0.8)[0]
            if k and k in self.vereadores:
                if k not in nomes:
                    nomes.append(k)
                if partido:
                    self.partidos_pdf[k][partido] += 1
        if re.search(r"(?i)p?residente\b", t[-1800:]) and len(re.findall(r"(?i)\bsecre", t[-1800:])) >= 2:
            return "MESA DA CÂMARA"  # assinado pela Mesa (presidente, 1o e 2o secretarios)
        # "NOME / (APELIDO) / Presidente da Camara Municipal": so no fecho do documento (no topo e destinatario de oficio)
        fecho = [ln.strip(" _\t") for ln in t[-1800:].splitlines()]
        for i, ln in enumerate(fecho):
            if not re.match(r"(?i)^(vice[- ]?)?presidente da c[âa]mara", ln):
                continue
            for j in range(i - 1, max(-1, i - 4), -1):
                cand = re.sub(r"(?i)^vereador[a]?\s+|\(cid:\d+\)", "", fecho[j]).strip()
                if re.search(r"(?i)excel|senhor", " ".join(fecho[max(0, j - 2):j + 1])):
                    break
                k = (ap.get(chave(cand)) or self.reg.resolver(cand, cutoff=0.85)[0]) if len(cand) > 3 else None
                if k and k in self.vereadores:
                    if k not in nomes:
                        nomes.append(k)
                    break
        if nomes:
            return " E ".join(self.vereadores[k]["nome"] for k in nomes)
        if mm := re.search(r"GABINETE (?:DO |DA )?VEREADOR[A]?\s+([A-ZÀ-Ü][A-ZÀ-Ü ]{5,60}?)\s*\n", t):
            return mm.group(1).strip()
        return None

    # ------------------------------------------------------------ votacoes (consolidado por dia)
    def carregar_votacoes(self):
        for arq in sorted((self.dados / "consolidado").glob("*.json")):
            c = json.loads(arq.read_text("utf-8"))
            dia = {"data": c["data"], "sessoes": c["sessoes"], "status": c["status"], "materias": [],
                   "noticias": c.get("noticias") or []}
            for mc in c["materias"]:
                if not mc["votacoes"]:
                    continue
                if mc["tipo"] == "RELATORIO":  # relatorio de comissao nao tem numero: um por dia de votacao
                    m = self.materia("RELATORIO", None, c["data"])
                else:
                    m = self.materia(mc["tipo"], mc["numero"], mc.get("ano") or (c["data"][:4] if mc["tipo"] in ("RQ", "MOCAO") else None))
                if mc.get("assunto") and (not m["assunto"] or (mc["tipo"] in ("RQ", "MOCAO", "RELATORIO"))):
                    m["assunto"] = mc["assunto"]
                if mc.get("autoria") and not m["autoria_txt"]:
                    m["autoria_txt"] = mc["autoria"]
                    m["autores"], m["autoria"] = self.autor(mc["autoria"])
                for pub in mc.get("diario_oficial") or []:
                    if pub.get("tipo") == "lei":
                        m["lei"] = {"numero": lei_num(pub["numero"]), "data": pub["data"], "url": pub.get("url")}
                    elif pub.get("tipo") == "veto" and not m["veto"]:
                        m["veto"] = {"alcance": pub.get("alcance") or "", "url": pub.get("url")}
                if mc["tipo"] == "VETO":
                    mv = re.search(r"PROJETO DE LEI(?: COMPLEMENTAR)?\s+N\S?\s*0*(\d{1,4})/(\d{4})", V._sem_acento_maiusc(mc.get("assunto") or ""))
                    pv = mc.get("projeto_vetado")  # resumo sem o numero do projeto: ligado pelo processo (consolidar)
                    if mv or pv:
                        pl = self.materia("PL", mv.group(1), mv.group(2)) if mv else self.materia(pv["tipo"], pv["numero"], pv["ano"])
                        alc = re.search(r"VETO (INTEGRAL|PARCIAL|TOTAL)", V._sem_acento_maiusc(mc.get("assunto") or ""))
                        pl["veto"] = {**(pl["veto"] or {}), "alcance": (alc.group(1).lower() if alc else (pl["veto"] or {}).get("alcance", "")),
                                      "resultado": mc.get("resultado_oficial") or (pl["veto"] or {}).get("resultado"),
                                      "data": c["data"], "pagina": m["slug"]}
                        if not pl["assunto"]:
                            mt = re.search(r'QUE\s*[“"]?(.+?)[”"]?\s*$', mc.get("assunto") or "")
                            pl["assunto"] = mt.group(1) if mt else None
                        m["pl_vetado"] = pl["slug"]
                dia["materias"].append(m)
                for x in mc["votacoes"]:
                    ev = self._evento(c, m, x)
                    m["eventos"].append(ev)
                    if ev["votos"]:
                        self.votacoes.append(ev)
                    for d in (x.get("conferencia") or {}).get("divergencias", []):
                        if d["tipo"] in ("voto_divergente", "resumo_inclui_nao_votante", "resumo_inclui_ausente"):
                            m["divergencias"].append({**d, "etapa": ev["etapa_txt"], "data": c["data"],
                                                      "vereador_txt": self._nome(d["vereador"])})
            dia["materias"] = list({id(m): m for m in dia["materias"]}.values())
            self.dias.append(dia)

    def ligar_oficios_de_veto(self):
        """Oficio do prefeito (numero, data, PDF) e a leitura das razoes do veto, no projeto vetado."""
        from . import vetos as VT

        assuntos = {(m["tipo"], m["numero"], m["ano"]): m["assunto"] or "" for m in self.materias.values()
                    if m["numero"] and m["ano"] and m["tipo"] in ("PL", "PLC")}
        for o in VT.oficios(self.dados, assuntos):
            m = self.materia(o["tipo"], o["numero"], o["ano"])
            v = m["veto"] or {}
            v.update({"alcance": v.get("alcance") or o["alcance"], "url": o["url"], "oficio": o["oficio"],
                      "data_oficio": o["data_oficio"], "ligacao": o["ligacao"]})
            leitura = AN.carregar(self.dados, "VETO", o["numero"], o["ano"])
            if leitura and leitura.get("tipo_analise") == "veto":
                a = leitura["analise"]
                v["leitura"] = {"resumo": a["resumo"], "o_que_foi_vetado": a["o_que_foi_vetado"], "razoes": a["razoes"],
                                "fundamento": a["fundamento"], "limitacoes": a["limitacoes"],
                                "modelo": re.sub(r"^\w+ \((.+)\)$", r"\1", leitura["modelo"]),
                                "fonte": "texto do ofício (transcrição automática do PDF escaneado)"
                                if "transcricao" in leitura["documento"]["fonte"] else "texto do ofício publicado no site da Câmara"}
            m["veto"] = v
            # a pagina da votacao do veto mostra o mesmo oficio
            vv = self.materias.get(f"veto-{o['numero']}-{o['ano']}") or self.materias.get(f"veto-{o['numero']}-x")
            if vv is not None:
                vv["veto"] = v

    def _nome(self, k: str) -> str:
        return self.vereadores[k]["exibicao"] if k in self.vereadores else display(k)

    def _evento(self, c: dict, m: dict, x: dict) -> dict:
        p = x.get("painel") or {}
        r = x.get("resumo") or {}
        votos, fonte = {}, None
        if p.get("votos") and p.get("completo"):
            votos, fonte = dict(p["votos"]), "painel"
        elif r.get("por_acao"):
            fonte = "resumo"
            for acao, lista in r["por_acao"].items():
                s = "SIM" if acao.lower().startswith(("aprova", "manuten")) else "NAO"
                for v in lista:
                    votos[v] = s
            data_s = (r.get("sessao") or {}).get("data") or c["data"]
            for v, st in (self.presencas.get(data_s) or {}).items():
                if v not in votos and st in ("ausente", "justificada"):
                    votos[v] = "AUSENTE"
        res = p.get("resultado") or ""
        if not res and r.get("resultado"):
            res = "APROVADO" if r["resultado"].startswith("aprovado") else "REJEITADO" if r["resultado"].startswith("rejeitado") else ""
        if votos:
            sim = sum(1 for v in votos.values() if v == "SIM")
            nao = sum(1 for v in votos.values() if v == "NAO")
        elif r.get("placar") and (r["placar"].get("favor") or r["placar"].get("contra")):
            sim, nao = r["placar"].get("favor"), r["placar"].get("contra")
        else:
            sim = nao = None
        etapa, etapa_txt = x["etapa"], rotulo_etapa(x)
        if etapa == "unica" and (ma := RE_ACESSORIA.search(p.get("lido") or "")):
            # painel: "PL nº 58/2026 - Parecer das emendas" e uma votacao de emenda/parecer, nao do projeto
            etapa_txt = ma.group(1)[:1].upper() + ma.group(1)[1:].lower()
            # "Parecer" sozinho: o painel nao diz se e favoravel ou contrario, entao o SIM fica sem sentido definido
            etapa = "parecer_emenda" if "emend" in etapa_txt.lower() and etapa_txt.lower().startswith("parecer") \
                else "emenda" if "emend" in etapa_txt.lower() else "parecer_comissao"
            if etapa == "parecer_comissao":
                etapa_txt = "Parecer da comissão"
        ev = {
            "data": c["data"], "materia": m, "etapa": etapa, "etapa_txt": etapa_txt,
            "resultado": res, "sim": sim, "nao": nao, "votos": votos, "fonte": fonte,
            "link": p.get("link"), "detalhe": r.get("detalhe"), "resumo_url": r.get("fonte"), "lido": p.get("lido"),
            "grade": [], "ordem": len(self.votacoes),
        }
        for k in LAYOUT_2026:
            if k in votos:
                ev["grade"].append({"v": self.vereadores.get(k), "voto": votos[k]})
        for k, v in votos.items():
            if k not in LAYOUT_2026 and k in self.vereadores:
                ev["grade"].append({"v": self.vereadores[k], "voto": v})
        ev["grade"].sort(key=lambda g: (["SIM", "NAO", "BRANCO", "AUSENTE", "?"].index(g["voto"]), g["v"]["exibicao"]))
        return ev

    # ------------------------------------------------------------ derivados
    def finalizar(self):
        for ev in self.votacoes:
            for k, v in ev["votos"].items():
                if k not in self.vereadores:
                    continue
                contra = v in ("SIM", "NAO") and ev["resultado"] in ("APROVADO", "REJEITADO") and \
                    ((v == "SIM") != (ev["resultado"] == "APROVADO"))
                self.vereadores[k]["votos"].append({"ev": ev, "voto": v, "contra": contra})
        manual = IM.carregar_manual(self.dados)
        rank = {"parecer_emenda": 0, "emenda": 1, "parecer": 2, "1a_discussao": 3, "2a_discussao": 4,
                "discussao_unica": 4, "unica": 5, "redacao_final": 6}
        ap = {chave(n): k for k, n in {**APELIDO, **APELIDO_EXTRA}.items()}
        for m in self.materias.values():
            m["eventos"].sort(key=lambda e: (e["data"], rank.get(e["etapa"], 5), e["ordem"]))
            m["titulo"] = _titulo(m)
            if m["tipo"] == "RELATORIO" and not m["autores"]:
                # relatorio e da comissao; se o painel mostrou o relator ("Autor: Vereador X"), ele entra como autor
                for e in m["eventos"]:
                    if (ma := RE_AUTOR_LIDO.search(e.get("lido") or "")):
                        k = ap.get(chave(ma.group(1))) or self.reg.resolver(ma.group(1), cutoff=0.8)[0]
                        if k in self.vereadores and k not in m["autores"]:
                            m["autores"].append(k)
                m["autoria"] = (", ".join(self.vereadores[k]["exibicao"] for k in m["autores"]) + " (relator)"
                                if m["autores"] else "Comissão de vereadores")
            if m["assunto"]:
                m["assunto"] = sem_homoglifos(m["assunto"])
            m["assunto_txt"] = frase(m["assunto"]) if m["assunto"] else ""
            m["situacao"], m["situacao_cls"] = _situacao(m)
            an = AN.carregar(self.dados, m["tipo"], m["numero"], m["ano"]) if m["numero"] and m["ano"] else None
            if an and an.get("tipo_analise") != "veto" and not an["documento"].get("so_ementa"):
                m["analise"] = an
            m["autores_obj"] = [self.vereadores[k] for k in m["autores"] if k in self.vereadores]
            m["ultima_data"] = max([e["data"] for e in m["eventos"]] + m["pautas"] or [""])
            if m["tipo"] in ("RQ", "MOCAO"):
                m["assunto_txt"] = _desc_curta(m["assunto"])
            m["tema"] = tema(m)
            m["relevancia"] = relevancia(m)
            m["impacto"] = IM.classificar(m, self.textos.get(m["slug"]), manual)
            for e in m["eventos"]:
                e["sentido"] = sentido(e)
            for k in m["autores"]:
                if k in self.vereadores:
                    self.vereadores[k]["projetos" if m["tipo"] not in ("RQ", "MOCAO") else "requerimentos"].append(m)
        for k, cont in self.partidos_pdf.items():
            v = self.vereadores[k]
            if not v["partido"]:
                v["partido"] = cont.most_common(1)[0][0]
                v["partido_fonte"] = "assinatura em projeto de lei"
            elif v["partido"]:
                v.setdefault("partido_fonte", "resumo oficial de sessão")
        for cargo, cont in self.cargos.items():
            if cont:
                self.vereadores[cont.most_common(1)[0][0]]["cargo"] = cargo
        arq_pm = self.dados / "partidos_manual.json"
        pm = json.loads(arq_pm.read_text("utf-8")) if arq_pm.exists() else {}
        for k, v in self.vereadores.items():
            if not v["partido"] and isinstance(pm.get(k), dict) and pm[k].get("partido"):
                v["partido"] = pm[k]["partido"]
                v["partido_fonte"] = pm[k].get("fonte") or "lista manual"
                v["partido_url"] = url_segura(pm[k].get("url"))
        for v in self.vereadores.values():
            if v["partido"]:
                v.setdefault("partido_fonte", "resumo oficial de sessão")
            c = Counter(x["voto"] for x in v["votos"])
            v["contagem"] = {k: c.get(k, 0) for k in ("SIM", "NAO", "BRANCO", "AUSENTE")}
            v["total_votacoes"] = len(v["votos"])
            v["contra_resultado"] = sum(1 for x in v["votos"] if x["contra"])
            v["votos"].sort(key=lambda x: (x["ev"]["data"], x["ev"]["ordem"]), reverse=True)
            v["projetos"].sort(key=lambda m: m["ultima_data"], reverse=True)
            v["requerimentos"].sort(key=lambda m: m["ultima_data"], reverse=True)
            pres = v["presenca"]
            v["sessoes_total"] = sum(pres.values())
            v["leis"] = sum(1 for m in v["projetos"] if m["lei"])
            v["faltas"] = pres.get("ausente", 0) + pres.get("justificada", 0)
        self.dias.sort(key=lambda d: d["data"], reverse=True)
        calcular_indice(self)
        calcular_executivo(self)

    def materias_publicas(self) -> list[dict]:
        tipos = ("PL", "PLC", "PR", "PDL", "PELOM")
        return sorted((m for m in self.materias.values() if m["tipo"] in tipos and m["numero"] and m["ano"]),
                      key=lambda m: (m["ultima_data"], int(m["numero"])), reverse=True)


TEMAS = [
    ("Homenagens, datas e nomes de lugares", r"DENOMINA|CALENDARIO|DIA MUNICIPAL|SEMANA MUNICIPAL|MES MUNICIPAL|TITULO DE CIDAD|"
     r"UTILIDADE PUBLICA|HOMENAG|APLAUSO|CONGRATULA|PATRIMONIO CULTURAL|VOTO DE PESAR|MEDALHA|TITULO DE \W*CIDAD|"
     r"INSTITUI\W+(NO MUNICIPIO DE CUBATAO\W+)?O \W*DIA D|\bDIA D[OAE]S? \W*[A-Z]+\W*(,|\bA SER CELEBRADO)"),
    ("Orçamento, impostos e finanças", r"ORCAMENT|CREDITO|ESTIMA A RECEITA|DESPESA|TRIBUT|IMPOSTO|\bTAXA|IPTU|\bISS\b|EMPRESTIMO|"
     r"FINANCIAMENTO|DIRETRIZES ORCAMENTARIAS|PLANO PLURIANUAL|FUNDO MUNICIPAL|GARANTIA DA UNIAO|DIVIDA|EMENDAS IMPOSITIVAS|"
     r"CONTRIBUICAO PARA (O CUSTEIO DA )?ILUMINACAO|ARRECADA"),
    ("Servidores e estrutura da Prefeitura", r"SERVIDOR|VENCIMENTO|\bCARGO|ESTRUTURA ADMINISTRATIVA|ESTRUTURA DA SECRETARIA|"
     r"REVISAO GERAL ANUAL|CARREIRA|ESTATUTO|CESSAO DE SERVIDORES|CONSELHO MUNICIPAL"),
    ("Saúde", r"SAUDE|AUTIS|\bTEA\b|DOENCA|HOSPITAL|MEDIC|GESTANTE|VACIN|FISIOTERAP|SANGUE|DEPENDENCIA|LUDOPATIA|PACIENTE|"
     r"DIABET|GLICOSE|INSULIN|CANCER|ONCOLOG|\bSUS\b|\bUBS\b|ENFERM|ODONTO|DENTIS|SAUDE MENTAL|PSICOLOG|CLINIC|EXAME|"
     r"REMEDIO|FARMAC|\bSAMU\b|URGENCIA E EMERGENCIA|OBESIDADE|BRONQUIOL|FIBROMIALG|SINDROME|TRANSTORNO|AMAMENT|"
     r"PARTO|PRE-NATAL|TROMBO|DOACAO DE (SANGUE|ORGAOS|MEDULA|LEITE)|EPILEPS|ALZHEIMER|HIPERTENS"),
    ("Educação e cultura", r"EDUCA|ESCOLA|CRECHE|ALUNO|ENSINO|CULTURA|ESPORT|LEITURA|BIBLIOTECA|CORRIDAS? DE RUA|CAMINHADA"),
    ("Assistência social e inclusão", r"DEFICIENCIA|IDOSO|MELHOR IDADE|ASSISTENCIA SOCIAL|VULNERAB|INCLUS|MULHER|CRIANCA|"
     r"ADOLESCENTE|EMPREGABILIDADE|FOME|ALIMENT|ACESSIBILIDADE|LIBRAS|MORADIA|ATIPIC|APRENDIZ"),
    ("Meio ambiente e animais", r"ANIMA|AMBIENT|RESIDUO|LIXO|ARBORIZ|MANGUE|RECICL|SONORO|POLUI"),
    ("Trânsito, transporte e cidade", r"TRANSITO|TRANSPORTE|ONIBUS|VEICULO|BICICLET|CALCADA|ESTACIONAMENTO|URBAN|IMOVEL|OBRA|"
     r"MOBILIDADE|FAIXA|ABASTECIMENTO DE AGUA|INTERNET|WI-?FI|ILUMINACAO PUBLICA"),
    ("Segurança", r"SEGURANCA PUBLICA|SEGURANCA|GUARDA CIVIL|GUARDA MUNICIPAL|VIGILANCIA|VIDEOMONITORAMENTO|CAMERAS?|VIOLENCIA|"
     r"POLICI|CRIME|DEFESA CIVIL|GUARDAS? CIVIS"),
    ("Funcionamento da Câmara", r"REGIMENTO|RESOLUCAO N|CAMARA MUNICIPAL|COMISSAO ESPECIAL|\bCEI\b|\bCEV\b|LEI ORGANICA|"
     r"PRORROGACAO DE CEV|ATO SOLENE|SESSAO SOLENE"),
]


def tema(m: dict) -> str:
    if m["tipo"] == "PELOM":
        return "Funcionamento da Câmara" if re.search("CAMARA", V._sem_acento_maiusc(m["assunto"] or "")) else "Lei Orgânica"
    u = V._sem_acento_maiusc(f"{m.get('assunto') or ''}")
    for nome, rx in TEMAS:
        if re.search(rx, u):
            return nome
    return "Outros"


def relevancia(m: dict) -> dict:
    """Regras publicas e objetivas (tambem descritas em 'Como funciona'). Nao avalia se e bom ou ruim."""
    alta, media = [], []
    t = m.get("tema")
    if t == "Orçamento, impostos e finanças":
        alta.append("Mexe no orçamento, em impostos ou nas finanças da cidade")
    if m["tipo"] == "PELOM":
        alta.append("Muda a Lei Orgânica, a lei mais importante do município")
    if t == "Servidores e estrutura da Prefeitura":
        alta.append("Mexe com servidores ou com a estrutura da Prefeitura")
    if m.get("veto"):
        alta.append("Foi vetado pelo prefeito")
    decisivos = [e for e in m["eventos"] if e["etapa"] not in ("parecer", "parecer_emenda", "emenda")]
    if any((e["nao"] or 0) >= 3 for e in decisivos):
        e = max(decisivos, key=lambda e: e["nao"] or 0)
        alta.append(f"Votação dividida ({e['sim']} a {e['nao']})")
    if any(e["resultado"] == "REJEITADO" for e in decisivos):
        alta.append("Foi rejeitado pela Câmara")
    if any(e["etapa"] == "parecer" and "contr" in e["etapa_txt"].lower() for e in m["eventos"]):
        media.append("Teve parecer contrário de comissão")
    if t in ("Saúde", "Educação e cultura", "Assistência social e inclusão", "Meio ambiente e animais",
             "Trânsito, transporte e cidade", "Segurança") and m["tipo"] in ("PL", "PLC"):
        media.append("Cria regra, programa ou obrigação para a cidade")
    if alta:
        return {"nivel": "alta", "motivos": alta + media}
    if media:
        return {"nivel": "media", "motivos": media}
    motivo = "Homenagem, data comemorativa ou nome de lugar" if t and t.startswith("Homenagens") else "Sem critério de destaque"
    return {"nivel": "baixa", "motivos": [motivo]}


def sentido(e: dict) -> str | None:
    """O que um SIM significa para o projeto nesta etapa."""
    t = e["etapa_txt"].lower()
    if e["etapa"] in ("emenda", "parecer_emenda"):
        return "emenda"
    if e["etapa"] == "parecer":
        return "inverso" if "contr" in t else "direto" if "favor" in t else None
    if e["etapa"] == "parecer_comissao":
        return None
    if e["materia"]["tipo"] == "VETO":
        return None
    return "direto"


# =============================================================== posicao da Prefeitura e partidos

def posicao_executivo(ev: dict) -> str | None:
    """Qual voto acompanha a Prefeitura nesta votacao: 'SIM', 'NAO' ou None (sem posicao definida).
    Projeto do prefeito: SIM aprova (no parecer contrario, NAO). Veto: SIM mantem o veto."""
    m = ev["materia"]
    if m["tipo"] == "VETO":
        return "SIM"
    if m.get("autoria") != "Prefeito Municipal" or ev.get("sentido") not in ("direto", "inverso"):
        return None
    return "SIM" if ev["sentido"] == "direto" else "NAO"


# titulos que viram parte do apelido de campanha ("Professora Cida", "Pastor Joao") e nao sao o nome
TITULOS = {"dr", "dra", "doutor", "doutora", "prof", "profa", "professor", "professora", "pastor", "pastora",
           "irmao", "irma", "dona", "seu", "sargento", "sgt", "cabo", "soldado", "delegado", "delegada",
           "vereador", "vereadora", "padre", "missionario", "missionaria", "enfermeiro", "enfermeira", "tio", "tia"}


def iniciais(nome: str) -> str:
    """Duas letras pro avatar sem foto, pulando titulo ("Professora Cida Lima" -> "CL", "Dr. Anderson de Lana" -> "AL").
    Titulo + uma palavra fica so com a inicial dela ("Pastor Joao" -> "J")."""
    palavras = [p for p in re.split(r"[\s.]+", nome) if p]
    sem_titulo = [p for p in palavras if slug(p) not in TITULOS] or palavras
    sem_ligacao = [p for p in sem_titulo if slug(p) not in {"da", "de", "do", "das", "dos", "e"}] or sem_titulo
    return "".join(p[0] for p in sem_ligacao[:2]).upper()


def dividida(ev: dict) -> bool:
    """Votacao em que a Camara se dividiu: entre quem votou sim ou nao, houve os dois.
    Na unanime todos votam igual, entao ela nao diz nada sobre afinidade entre vereadores,
    partidos ou com a Prefeitura; as contagens '_div' abaixo usam so as divididas."""
    vs = set(ev["votos"].values())
    return "SIM" in vs and "NAO" in vs


def calcular_executivo(b: "Base") -> None:
    """v['executivo'] = votos com e contra a posicao da Prefeitura (todas e so as divididas);
    b.partidos = metricas por partido."""
    for v in b.vereadores.values():
        com, contra, contra_lista, div_com, div_contra = 0, 0, [], 0, 0
        for x in v["votos"]:
            pos = posicao_executivo(x["ev"])
            if pos is None or x["voto"] not in ("SIM", "NAO"):
                continue
            junto = x["voto"] == pos
            if junto:
                com += 1
            else:
                contra += 1
                contra_lista.append(x["ev"])
            if dividida(x["ev"]):
                div_com += junto
                div_contra += not junto
        v["executivo"] = {"com": com, "contra": contra, "contra_lista": contra_lista,
                          "div_com": div_com, "div_contra": div_contra}

    grupos: dict[str, list[str]] = defaultdict(list)
    for k, v in b.vereadores.items():
        if v.get("partido"):
            grupos[v["partido"]].append(k)
    partidos = {}
    for sigla, ks in grupos.items():
        # coesao: em cada votacao com 2+ membros votando sim/nao, quantos acompanharam a maioria do partido
        coes, n_vot, rachas, coes_div = [], 0, [], []
        for ev in b.votacoes:
            vs = [ev["votos"].get(k) for k in ks if ev["votos"].get(k) in ("SIM", "NAO")]
            if len(vs) < 2:
                continue
            n_vot += 1
            c = Counter(vs)
            coes.append(c.most_common(1)[0][1] / len(vs))
            if dividida(ev):
                coes_div.append(coes[-1])
            if len(c) > 1:
                rachas.append(ev)
        com = sum(b.vereadores[k]["executivo"]["com"] for k in ks)
        contra = sum(b.vereadores[k]["executivo"]["contra"] for k in ks)
        div_com = sum(b.vereadores[k]["executivo"]["div_com"] for k in ks)
        div_contra = sum(b.vereadores[k]["executivo"]["div_contra"] for k in ks)
        titulares = [k for k in ks if b.vereadores[k]["em_exercicio"]]
        notas = [b.vereadores[k]["indice"]["nota"] for k in titulares if not b.vereadores[k]["indice"]["parcial"]]
        partidos[sigla] = {
            "sigla": sigla, "membros": ks, "em_exercicio": titulares,
            "indice_medio": round(sum(notas) / len(notas), 1) if notas else None,
            "executivo": {"com": com, "contra": contra, "div_com": div_com, "div_contra": div_contra},
            "coesao": round(100 * sum(coes) / len(coes)) if coes else None, "votacoes_coesao": n_vot,
            "coesao_div": round(100 * sum(coes_div) / len(coes_div)) if coes_div else None,
            "votacoes_coesao_div": len(coes_div),
            "rachas": rachas,
            "projetos": len({m["slug"] for k in ks for m in b.vereadores[k]["projetos"]}),
            "leis": len({m["slug"] for k in ks for m in b.vereadores[k]["projetos"] if m["lei"]}),
            "contra_resultado": sum(b.vereadores[k].get("contra_resultado", 0) for k in ks),
        }
    b.partidos = partidos


# =============================================================== indice de atuacao (0 a 10)

APROVADOS = ("aprovado", "lei", "veto")
TIPOS_PRODUCAO = ("PL", "PLC", "PR", "PDL", "PELOM")
MIN_SESSOES = 10
MIN_VOTACOES_P2 = 10  # menos que isso fora da presidencia: amostra pequena demais pro pilar Participacao
RE_ORCAMENTO = re.compile(r"(?i)ESTIMA A RECEITA E FIXA A DESPESA|DIRETRIZES OR[ÇC]AMENT[ÁA]RIAS|PLANO PLURIANUAL")
RE_AUTOR_LIDO = re.compile(r"Autor(?:ia)?\s*:\s*(?:Vereador[a]?\s+)?(.+)$", re.I)


def _br(x: float, casas: int = 2) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def quem_presidia(ev: dict, pres: str | None, vice: str | None) -> str | None:
    """Deducao pelo painel: o presidente preside por padrao (aparece presente sem votar). Se ele esta ausente
    ou votou e o vice aparece presente sem votar, quem estava na cadeira era o vice. Nao e registro oficial."""
    vt = ev.get("votos") or {}
    p, v = vt.get(pres), vt.get(vice)
    if p == "BRANCO":
        return pres
    if p in ("AUSENTE", "SIM", "NAO", None) and v == "BRANCO":
        return vice
    return None


def _pct(a: float, b: float) -> float:
    return a / b if b else 0.0


def calcular_indice(b: "Base") -> None:
    """Indice de Atuacao em 4 pilares (25 + 25 + 35 + 15 = 100 pontos, exibido de 0 a 10).
    Toda conta fica registrada em v['indice']['pilares'][...]['itens'][...]['conta'] (memoria de calculo)."""
    ap = {chave(n): k for k, n in {**APELIDO, **APELIDO_EXTRA}.items()}
    vs = b.vereadores

    # producao ponderada: faixa de impacto (simbolico 0,2 ... estrutural 1,5) e coautoria (1/raiz de k)
    prod = {k: {"apresentados": 0.0, "aprovados": 0.0, "leis": 0.0, "n_ap": 0, "n_aprov": 0, "n_leis": 0,
                "faixas": Counter()} for k in vs}
    fisc = {k: {"rq": 0.0, "n_rq": 0, "emendas": 0.0, "n_em": 0, "faixas": Counter()} for k in vs}
    for m in b.materias.values():
        autores = [k for k in m["autores"] if k in vs]
        if not autores:
            continue
        w = m["impacto"]["peso"] / (len(autores) ** 0.5)
        for k in autores:
            if m["tipo"] in TIPOS_PRODUCAO:
                prod[k]["apresentados"] += w
                prod[k]["n_ap"] += 1
                prod[k]["faixas"][m["impacto"]["nome"]] += 1
                if m["situacao_cls"] in APROVADOS:
                    prod[k]["aprovados"] += w
                    prod[k]["n_aprov"] += 1
                if m["lei"] or (m["veto"] or {}).get("resultado") == "veto_derrubado":
                    prod[k]["leis"] += w
                    prod[k]["n_leis"] += 1
            elif m["tipo"] == "RQ" and m["situacao_cls"] in APROVADOS:
                fisc[k]["rq"] += w
                fisc[k]["n_rq"] += 1
                fisc[k]["faixas"][m["impacto"]["nome"]] += 1
    # emendas e relatorios: autor lido no painel (so desde set/2026)
    vistos = set()
    for m in b.materias.values():
        for e in m["eventos"]:
            if e["etapa"] not in ("emenda", "unica") or not e.get("lido"):
                continue
            if e["etapa"] == "unica" and m["tipo"] != "RELATORIO":
                continue
            ma = RE_AUTOR_LIDO.search(e["lido"])
            k = ap.get(chave(ma.group(1))) if ma else None
            k = k or (b.reg.resolver(ma.group(1), cutoff=0.8)[0] if ma else None)
            if k in fisc and (m["slug"], k) not in vistos:
                vistos.add((m["slug"], k))
                fisc[k]["emendas"] += 1
                fisc[k]["n_em"] += 1

    pres = next((k for k, v in vs.items() if v.get("cargo") == "presidente"), None)
    vice = next((k for k, v in vs.items() if v.get("cargo") == "vice"), None)
    presidiu: dict[int, str] = {}  # id(ev) -> slug de quem estava na cadeira
    for v in vs.values():
        for x in v["votos"]:
            if x["ev"]["fonte"] == "painel" and id(x["ev"]) not in presidiu:
                presidiu[id(x["ev"])] = quem_presidia(x["ev"], pres, vice)

    base_norm = [k for k, v in vs.items() if v["em_exercicio"] and v["sessoes_total"] >= MIN_SESSOES]
    def teto(d, campo):
        # referencia = media dos 3 maiores (na escala da raiz), para um caso fora da curva nao achatar todo mundo
        top = sorted((d[k][campo] ** 0.5 for k in base_norm), reverse=True)[:3]
        return sum(top) / len(top) if top else 0.0
    tetos = {c: teto(prod, c) for c in ("apresentados", "aprovados", "leis")}
    tetos.update({c: teto(fisc, c) for c in ("rq", "emendas")})

    def rel(x: float, ref: float) -> float:  # raiz da soma ponderada / referencia, com teto em 1
        return min(1.0, _pct(x ** 0.5, ref))

    def faixas_txt(c: Counter) -> str:
        return ", ".join(f"{n} {nome.lower()}" for nome, n in c.most_common()) or "nenhum"

    for k, v in vs.items():
        pres = v["presenca"]
        s_tot = v["sessoes_total"]
        s_p, s_j, s_a = pres.get("sim", 0), pres.get("justificada", 0), pres.get("ausente", 0)
        painel = [x for x in v["votos"] if x["ev"]["fonte"] == "painel"]
        c = Counter(x["voto"] for x in painel)
        # participacao: votacoes em que ele estava na cadeira da presidencia nao entram
        n_presidiu = sum(1 for x in painel if presidiu.get(id(x["ev"])) == k)
        votaveis = [x for x in painel if presidiu.get(id(x["ev"])) != k]
        cv = Counter(x["voto"] for x in votaveis)
        presente_painel = cv["SIM"] + cv["NAO"] + cv["BRANCO"]
        alta = [x for x in votaveis if x["ev"]["materia"]["relevancia"]["nivel"] == "alta"]
        ca = Counter(x["voto"] for x in alta)
        presente_alta = ca["SIM"] + ca["NAO"] + ca["BRANCO"]
        presidente = v.get("cargo") == "presidente"

        def item(nome, pts, mx, conta):
            return {"nome": nome, "pontos": round(pts, 2), "max": mx, "conta": conta}

        a1 = 15 * max(0.0, _pct(s_p - 0.5 * s_j - 1.5 * s_a, s_tot))
        b1 = 10 * (1 - _pct(c["AUSENTE"], len(painel))) if painel else 0.0
        pil1 = [item("Presença nas sessões", a1, 15,
                     f"{s_p} presenças, {s_j} faltas justificadas (peso 0,5) e {s_a} sem justificativa (peso 1,5) em {s_tot} sessões: "
                     f"15 × ({s_p} − 0,5×{s_j} − 1,5×{s_a}) / {s_tot}"),
                item("No plenário na hora de votar", b1, 10,
                     f"ausente em {c['AUSENTE']} de {len(painel)} votações do painel (desde set/2026): 10 × (1 − {c['AUSENTE']}/{len(painel)})"
                     if painel else "sem votações do painel")]
        a2 = 15 * _pct(cv["SIM"] + cv["NAO"], presente_painel)
        b2 = 10 * _pct(ca["SIM"] + ca["NAO"], presente_alta)
        obs_pres = (f" (presidiu outras {n_presidiu}, que ficam fora da conta: quem conduz a votação não vota)" if n_presidiu else "")
        pil2 = [item("Votou quando estava presente", a2, 15,
                     f"votou sim ou não em {cv['SIM'] + cv['NAO']} das {presente_painel} votações do painel em que estava presente{obs_pres}"),
                item("Votou nos projetos em destaque", b2, 10,
                     f"votou sim ou não em {ca['SIM'] + ca['NAO']} das {presente_alta} votações de projetos em destaque em que estava presente")]
        p = prod[k]
        pil3 = [item("Projetos apresentados", 15 * rel(p["apresentados"], tetos["apresentados"]), 15,
                     f"{p['n_ap']} projetos ({faixas_txt(p['faixas'])}); soma ponderada {_br(p['apresentados'])} "
                     f"(simbólico 0,2, autorizativo 0,5, normativo 1, estrutural 1,5; coautoria divide por √autores). "
                     f"Conta a raiz da soma: √{_br(p['apresentados'])} = {_br(p['apresentados'] ** 0.5)}, "
                     f"comparada à média dos 3 maiores da Câmara ({_br(tetos['apresentados'])})"),
                item("Projetos aprovados", 10 * rel(p["aprovados"], tetos["aprovados"]), 10,
                     f"{p['n_aprov']} aprovados, soma ponderada {_br(p['aprovados'])}; √ = {_br(p['aprovados'] ** 0.5)}, "
                     f"referência {_br(tetos['aprovados'])}"),
                item("Viraram lei", 10 * rel(p["leis"], tetos["leis"]), 10,
                     f"{p['n_leis']} viraram lei (Diário Oficial) ou tiveram o veto derrubado, soma ponderada {_br(p['leis'])}; "
                     f"√ = {_br(p['leis'] ** 0.5)}, referência {_br(tetos['leis'])}")]
        f = fisc[k]
        pil4 = [item("Requerimentos aprovados", 10 * rel(f["rq"], tetos["rq"]), 10,
                     f"{f['n_rq']} requerimentos ({faixas_txt(f['faixas'])}); soma ponderada {_br(f['rq'])} "
                     f"(investigação 1, pedido ao Executivo 0,5, procedimento ou organização de evento 0,2); "
                     f"√ = {_br(f['rq'] ** 0.5)}, referência {_br(tetos['rq'])}"),
                item("Emendas e relatórios de comissão", 5 * rel(f["emendas"], tetos["emendas"]), 5,
                     f"{f['n_em']} emendas ou relatórios votados com autoria no painel (desde set/2026); "
                     f"√ = {_br(f['emendas'] ** 0.5)}, referência {_br(tetos['emendas'])}")]
        sem_painel = not painel
        if sem_painel:  # nao exerceu mandato no periodo do painel: o item nao conta (peso redistribuido)
            pil1[1]["nao_se_aplica"] = True
            pil1[1]["conta"] = "não exerceu mandato no período com painel (desde set/2026); item não entra na nota"
            for it in pil2:
                it["conta"] = "não exerceu mandato no período com painel (desde set/2026)"
        pilares = [
            {"id": "assiduidade", "nome": "Assiduidade", "max": 25 if not sem_painel else 15, "itens": pil1},
            {"id": "participacao", "nome": "Participação nas votações", "max": 25, "itens": pil2,
             "nao_se_aplica": sem_painel or presente_painel < MIN_VOTACOES_P2,
             "motivo": ("sem_painel" if sem_painel else "presidiu" if presente_painel < MIN_VOTACOES_P2 and n_presidiu
                        else "poucas_votacoes" if presente_painel < MIN_VOTACOES_P2 else None),
             "presidiu": n_presidiu},
            {"id": "producao", "nome": "Produção legislativa", "max": 35, "itens": pil3},
            {"id": "fiscalizacao", "nome": "Fiscalização e plenário", "max": 15, "itens": pil4},
        ]
        for pl in pilares:
            pl["pontos"] = round(sum(i["pontos"] for i in pl["itens"] if not i.get("nao_se_aplica")), 2)
        conta = [pl for pl in pilares if not pl.get("nao_se_aplica")]
        total_max = sum(pl["max"] for pl in conta)
        nota = 10 * sum(pl["pontos"] for pl in conta) / total_max if total_max else 0
        v["indice"] = {"nota": round(nota, 1), "pilares": pilares, "parcial": s_tot < MIN_SESSOES or sem_painel,
                       "presidente": presidente, "pontos_validos": total_max}

    # media da Camara (titulares com amostra cheia)
    for pl_i in range(4):
        vals = [vs[k]["indice"]["pilares"][pl_i]["pontos"] for k in base_norm
                if not vs[k]["indice"]["pilares"][pl_i].get("nao_se_aplica")]
        media = round(sum(vals) / len(vals), 2) if vals else 0
        for v in vs.values():
            v["indice"]["pilares"][pl_i]["media_camara"] = media
    notas = [vs[k]["indice"]["nota"] for k in base_norm]
    for v in vs.values():
        v["indice"]["media_camara"] = round(sum(notas) / len(notas), 1) if notas else 0


def _data_pauta(t: str) -> str | None:
    u = V._sem_acento_maiusc(t[:400])
    mm = re.search(r"DIA (\d{1,2}) DE ([A-Z]+) DE (\d{4})", u)
    if not mm:
        return None
    nomes = [chave(x).upper() for x in MESES]
    if mm.group(2) not in nomes:
        return None
    return f"{mm.group(3)}-{nomes.index(mm.group(2)) + 1:02d}-{int(mm.group(1)):02d}"


RE_PARTIDOS = r"(PSDB|PSB|PSD|PL|PT|MDB|PP|PDT|PODEMOS|PODE|REPUBLICANOS|UNI[ÃA]O BRASIL|AGIR|AVANTE|SOLIDARIEDADE|CIDADANIA|PSOL|NOVO|PRD|PV|PCDOB|DC|MOBILIZA)"


def _assinaturas(t: str) -> list[tuple[str, str | None]]:
    """Assinaturas 'Nome / Vereador PARTIDO' ou 'Vereador Nome - PARTIDO' -> [(nome, partido)]."""
    linhas = [ln.strip(" _\t") for ln in t.splitlines()]
    out = []
    for i, ln in enumerate(linhas):
        mm = re.match(r"(?i)^vereador[a]?\b\s*(.*)$", ln)
        if not mm or any(re.search(r"(?i)excel|senhor|^a\s*$|^ao\s", x) for x in linhas[max(0, i - 2):i]):
            continue  # destinatario de oficio ("A Vossa Excelencia o Senhor Vereador X, Presidente"), nao autor
        resto = re.sub(r"(?i)^[\s\-–—]*cubat[ãa]o\b\s*", "", mm.group(1))  # "Vereador–Cubatao"
        pm = re.search(RE_PARTIDOS, resto, re.I)
        partido = pm.group(1).upper().replace("UNIAO", "UNIÃO") if pm else None
        nome = re.split(r"\s+[-–]\s+|" + RE_PARTIDOS, resto, flags=re.I)[0].strip(" -–") if resto else ""
        if len(nome) < 4:
            j = i - 1
            while j >= 0 and not linhas[j]:
                j -= 1
            nome = re.sub(r"\s*\(([A-Z]{2,12})\)\s*$", "", linhas[j]) if j >= 0 else ""
            if j >= 0 and (pp := re.search(r"\(([A-Z]{2,12})\)\s*$", linhas[j])) and not partido:
                partido = pp.group(1)
        if 4 <= len(nome) <= 60 and not re.search(r"\d|c[âa]mara|presidente|sala|nobres", nome, re.I):
            out.append((nome, partido))
    return out


def _desc_curta(t: str | None) -> str:
    """'Aprovado o Requerimento n 61, de autoria do Vereador X, solicitando Y' -> 'Solicitando Y'."""
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"^Aprovad[oa]s?\s+(?:o|a)\s+\w+\s+n\S*\s*[\d.]+(?:/\d{4})?,?\s*", "", t, flags=re.I)
    t = re.sub(r"^de autoria d[oa]s?\s+Vereador(?:a|es)?\s+.+?,\s*", "", t, flags=re.I)
    return (t[:1].upper() + t[1:]) if t else ""


def _titulo(m: dict) -> str:
    if m["tipo"] == "RELATORIO":
        a, mes, d = (m["ano"] or "0000-00-00").split("-")
        return f"Relatório de comissão ({d}/{mes}/{a})"
    n = f"{m['numero']}/{m['ano']}" if m["ano"] else (m["numero"] or "")
    if m["tipo"] in ("MOCAO", "RELATORIO"):
        return f"{NOME_TIPO[m['tipo']]} {n}".strip()
    return f"{m['tipo']} {n}"


def _situacao(m: dict) -> tuple[str, str]:
    if m["lei"]:
        return f"Virou a Lei {m['lei']['numero']}", "lei"
    if m["veto"]:
        r = m["veto"].get("resultado") or ""
        if r == "veto_derrubado":
            return "Veto do prefeito derrubado pela Câmara", "veto"
        if r == "veto_mantido":
            return f"Vetado pelo prefeito ({m['veto']['alcance']}); veto mantido", "veto"
        if not m["eventos"] and not m["pautas"] and (m["veto"].get("data_oficio") or "9999") < f"{ANO_INICIO}-01-01":
            # veto de antes da cobertura: a votacao pode ter acontecido e o site nao tem como saber
            m["veto"]["fora_da_cobertura"] = True
            return f"Vetado pelo prefeito ({m['veto']['alcance']}) antes de {ANO_INICIO}; o site não acompanha votações anteriores", "veto"
        return f"Vetado pelo prefeito ({m['veto']['alcance']}); falta a Câmara votar o veto", "veto"
    decisivos = [e for e in m["eventos"] if e["etapa"] not in ACESSORIAS and e["resultado"]]
    if decisivos:
        u = decisivos[-1]
        if u["resultado"] == "REJEITADO":
            return "Rejeitado pela Câmara", "rejeitado"
        if u["etapa"] in FINAIS:
            return "Aprovado pela Câmara", "aprovado"
        return f"Aprovado em {u['etapa_txt'].lower()}", "andamento"
    com_res = [e for e in m["eventos"] if e["resultado"]]
    if com_res:
        u = com_res[-1]
        return f"{u['etapa_txt']}: {'aprovado' if u['resultado'] == 'APROVADO' else 'rejeitado'}", "andamento"
    if m["pautas"]:
        return "Na pauta, sem votação registrada", "pauta"
    return "Protocolado", "pauta"


_ACENTOS = {"Camara": "Câmara", "Diario Oficial": "Diário Oficial", "oficio": "ofício", "transcricao": "transcrição", "automatica": "automática"}


def _com_acento(t: str) -> str:
    """As fontes gravadas no cache da analise vem sem acento (identificador); na tela vao com acento."""
    for a, b in _ACENTOS.items():
        t = re.sub(rf"\b{a}\b", b, t)
    return t


def decisiva(m: dict) -> dict | None:
    """A votacao que decidiu a materia (a que cartao, resumo e carrossel mostram).
    Nunca emenda nem parecer; prefere a etapa final (2a discussao, discussao unica, veto); so com placar."""
    evs = sorted((e for e in m["eventos"] if e["etapa"] not in ACESSORIAS and e["sim"] is not None),
                 key=lambda e: (e["data"], e.get("ordem", 0)))
    if not evs:
        par = sorted((e for e in m["eventos"] if e["etapa"] == "parecer" and e["sim"] is not None
                      and e.get("sentido") in ("direto", "inverso")), key=lambda e: (e["data"], e.get("ordem", 0)))
        return par[-1] if par else None
    finais = [e for e in evs if e["etapa"] in FINAIS or m["tipo"] == "VETO"]
    return (finais or evs)[-1]


def montar(dados: Path) -> Base:
    b = Base(dados)
    b.carregar_vereadores()
    b.carregar_pautas_e_documentos()
    b.carregar_votacoes()
    b.ligar_oficios_de_veto()
    b.finalizar()
    return b


# =============================================================== exportacao (consumida pelo app React em frontend/)

def _ev_json(ev: dict, vslug: dict) -> dict:
    return {
        "id": ev["id"], "data": ev["data"], "materia": ev["materia"]["slug"], "etapa": ev["etapa"],
        "etapa_txt": ev["etapa_txt"], "resultado": ev["resultado"] or None, "sim": ev["sim"], "nao": ev["nao"],
        "fonte": ev["fonte"], "link": url_segura(ev["link"]), "resumo_url": url_segura(ev["resumo_url"]),
        "detalhe": ev["detalhe"],
        "votos": {vslug[k]: v for k, v in ev["votos"].items() if k in vslug},
        "sentido": ev.get("sentido"),
    }


FOTOS_ORIGINAIS = RAIZ / "fotos"


def preparar_fotos(vereadores: dict) -> dict[str, str]:
    """Fotos colocadas pelo responsavel do site em fotos/ (qualquer nome que lembre o vereador:
    'xuxa.jpg', 'Daniel Barbosa.png', 'DANIEL_BARBOSA_DE_ASSIS.jpeg'). Recorta quadrado puxando
    pro rosto, reduz pra 480 px e grava docs/fotos/<slug>.webp. Devolve {slug: caminho no site}."""
    from PIL import Image, ImageOps

    destino = RAIZ / "docs" / "fotos"
    destino.mkdir(parents=True, exist_ok=True)
    if not FOTOS_ORIGINAIS.exists():
        return {}
    nomes = {}
    for v in vereadores.values():
        for n in (v["slug"], v["nome"], v.get("apelido") or ""):
            if n:
                nomes[slug(n)] = v["slug"]
    out = {}
    for arq in sorted(FOTOS_ORIGINAIS.iterdir()):
        if arq.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        # "ivan.jpg..jpg", "guilherme_amaral..jpg": tira extensoes e pontos repetidos
        base = re.sub(r"(?i)(\.+(jpe?g|png|webp))+\.*$", "", arq.name).strip(". ")
        k = slug(base)
        alvo = nomes.get(k)
        if not alvo:
            import difflib
            hit = difflib.get_close_matches(k, list(nomes), n=1, cutoff=0.75)
            alvo = nomes[hit[0]] if hit else None
        if not alvo and k:
            # todas as palavras do arquivo aparecem no nome de um vereador so ("ivan", "guilherme amaral")
            palavras = set(k.split("-")) - {"da", "de", "do", "dos", "das", "e"}
            donos = {s_ for n, s_ in nomes.items() if palavras <= set(n.split("-"))}
            alvo = donos.pop() if len(donos) == 1 else None
        if not alvo:
            print(f"  ! foto sem vereador correspondente: {arq.name}")
            continue
        final = destino / f"{alvo}.webp"
        # versao pequena (160 px) pras listas, onde a foto aparece com 56 a 72 px: a de 480 px pesava ~360 KB na home
        pequena = destino / f"{alvo}-p.webp"
        if any(not f.exists() or f.stat().st_mtime < arq.stat().st_mtime for f in (final, pequena)):
            im = ImageOps.exif_transpose(Image.open(arq)).convert("RGB")
            lado = min(im.size)
            x = (im.width - lado) // 2
            y = max(0, min(int(im.height * 0.08), im.height - lado)) if im.height > im.width else 0
            quadrada = im.crop((x, y, x + lado, y + lado))
            alvo_px = min(lado, 480)  # nao amplia foto pequena (fica borrada)
            quadrada.resize((alvo_px, alvo_px), Image.LANCZOS).save(final, "WEBP", quality=85)
            p_px = min(lado, 160)
            quadrada.resize((p_px, p_px), Image.LANCZOS).save(pequena, "WEBP", quality=82)
        out[alvo] = f"fotos/{alvo}.webp"
        out[alvo + "-p"] = f"fotos/{alvo}-p.webp"
    return out


def _explicacao(m: dict, explic: dict) -> dict | None:
    if m["analise"]:
        a = m["analise"]
        return {"texto": a["analise"]["resumo"], "base": "o texto integral do projeto",
                "modelo": re.sub(r"^\w+ \((.+)\)$", r"\1", a["modelo"])}
    e = explic.get(m["slug"])
    if e and "incompleta" not in e["texto"].lower():
        return {"texto": e["texto"], "base": "a descrição oficial (ementa)", "modelo": e["modelo"]}
    return None


def _contato(dados: Path) -> dict:
    """data/contato.json: por onde o morador avisa um erro ({"email": ..., "whatsapp": "5513...", "formulario": https://...}).
    Vazio = so copiar o texto e GitHub."""
    arq = Path(dados) / "contato.json"
    c = json.loads(arq.read_text("utf-8")) if arq.exists() else {}
    email = str(c.get("email") or "").strip()
    zap = re.sub(r"\D", "", str(c.get("whatsapp") or ""))
    return {"email": email if re.fullmatch(r"[^@\s<>\"']+@[^@\s<>\"']+\.[a-z]{2,}", email) else None,
            "whatsapp": zap if 12 <= len(zap) <= 13 else None,
            "formulario": url_segura(c.get("formulario"))}


def exportar(dados: Path, saida: Path | None = None) -> dict:
    """Grava docs/data/dados.json (tudo que o app precisa) e docs/data/analises/<projeto>.json (sob demanda)."""
    dados = Path(dados)
    saida = Path(saida or RAIZ / "docs" / "data")
    b = montar(dados)
    vslug = {k: v["slug"] for k, v in b.vereadores.items()}
    publicas = b.materias_publicas()
    ids_publicas = {m["id"] for m in publicas}
    eventos = sorted((ev for m in b.materias.values() for ev in m["eventos"]), key=lambda e: (e["data"], e["ordem"]))
    for i, ev in enumerate(eventos):
        ev["id"] = i
    for m in b.materias.values():
        m["tem_pagina"] = bool(m["eventos"]) or (bool(m["numero"]) and m["id"] in ids_publicas)
    paginas = {m["slug"] for m in b.materias.values() if m["tem_pagina"]}
    # camara/vigia.py: copia no Wayback (so a que confere com o sha256 coletado) e documento que sumiu ou mudou
    arquivo = json.loads((dados / "arquivo.json").read_text("utf-8")) if (dados / "arquivo.json").exists() else {}
    vigia = json.loads((dados / "vigia.json").read_text("utf-8")) if (dados / "vigia.json").exists() else {}
    alertas = VG.alertas(vigia)

    def doc_arquivo(u: str | None) -> str | None:
        a = arquivo.get(u or "") or {}
        return url_segura(a.get("wayback")) if a.get("confere") and _host_ok(a.get("wayback"), "web.archive.org") else None

    def doc_alerta(u: str | None) -> dict | None:
        ev = alertas.get(u or "")
        return {"tipo": ev["tipo"], "quando": ev["quando"][:10]} if ev else None

    if saida.exists():
        shutil.rmtree(saida)
    (saida / "analises").mkdir(parents=True)

    fotos = preparar_fotos(b.vereadores)
    EX.gerar(dados, [{"id": m["slug"], "tipo": NOME_TIPO.get(m["tipo"], m["tipo"]), "titulo": m["titulo"],
                      "autoria": m["autoria"], "ementa": m["assunto_txt"]}
                     for m in b.materias.values() if m["tem_pagina"] and not m["analise"]])
    explic = EX.carregar(dados)
    vereadores = []
    for v in sorted(b.vereadores.values(), key=lambda v: v["exibicao"]):
        if len(v["exibicao"]) > 40:  # nada limita o apelido; acima disso o nome quebra feio no celular
            print(f"  ! nome de exibicao longo ({len(v['exibicao'])} letras), conferir no celular: {v['exibicao']}")
        if not v["em_exercicio"] and v["sessoes_total"] < 1:
            vslug.pop(v["chave"], None)  # suplente de 1 ou 2 sessoes: aparece so pelo nome, sem pagina
            continue
        vereadores.append({
            "slug": v["slug"], "exibicao": v["exibicao"], "nome": v["nome"], "iniciais": v["iniciais"],
            "partido": v["partido"], "partido_fonte": v.get("partido_fonte"), "partido_url": v.get("partido_url"),
            "cargo": v.get("cargo"),
            "executivo": {"com": v["executivo"]["com"], "contra": v["executivo"]["contra"],
                          "contra_ids": [e["id"] for e in v["executivo"]["contra_lista"]],
                          "div_com": v["executivo"]["div_com"], "div_contra": v["executivo"]["div_contra"]},
            "em_exercicio": v["em_exercicio"], "contagem": v["contagem"], "total_votacoes": v["total_votacoes"],
            "contra_resultado": v["contra_resultado"], "sessoes_total": v["sessoes_total"], "presenca": v["presenca"],
            "faltas": v["faltas"], "leis": v["leis"], "indice": v["indice"],
            "foto": fotos.get(v["slug"]),
            "foto_p": fotos.get(v["slug"] + "-p"),
            "projetos": [m["slug"] for m in v["projetos"] if m["slug"] in paginas],
            "requerimentos": [m["slug"] for m in v["requerimentos"] if m["slug"] in paginas],
        })
    materias = []
    for m in b.materias.values():
        if not m["tem_pagina"]:
            continue
        if m["analise"]:
            an = m["analise"]
            pasta_an = (saida / "analises").resolve()
            arq_an = (pasta_an / f"{slug(m['slug'])}.json").resolve()
            if arq_an.is_relative_to(pasta_an):
                arq_an.write_text(json.dumps({
                    "modelo": re.sub(r"^\w+ \((.+)\)$", r"\1", an["modelo"]),
                    "fonte": _com_acento(an["documento"]["fonte"].split(" (")[0]), **{k: an["analise"][k] for k in (
                        "resumo", "o_que_muda", "quem_e_afetado", "justificativa_do_autor", "pontos_de_atencao", "limitacoes")},
                    **{k: an["analise"].get(k, v) for k, v in (
                        ("de_onde_sai_o_dinheiro", ""), ("o_que_falta_definir", []), ("palavras_dificeis", []))},
                }, ensure_ascii=False), "utf-8")
        lei_obj = {**m["lei"], "url": url_segura(m["lei"].get("url")), **(PD.da_lei(dados, m["lei"]) or {})} if m["lei"] else None
        veto_obj = ({**m["veto"], "url": url_segura(m["veto"].get("url"))}
                    if m["veto"] and "url" in m["veto"] else m["veto"])
        materias.append({
            "slug": m["slug"], "titulo": m["titulo"], "tipo": m["tipo"], "tipo_nome": NOME_TIPO.get(m["tipo"], m["tipo"]),
            "numero": m["numero"], "ano": m["ano"], "assunto": m["assunto_txt"], "autoria": m["autoria"],
            "autores": [vslug[k] for k in m["autores"] if k in vslug], "situacao": m["situacao"],
            "situacao_cls": m["situacao_cls"], "pautas": m["pautas"], "documento": url_segura(m["documento"]),
            "documento_arquivo": doc_arquivo(m["documento"]), "documento_alerta": doc_alerta(m["documento"]),
            "lei": lei_obj, "veto": veto_obj, "ultima_data": m["ultima_data"], "eventos": [e["id"] for e in m["eventos"]],
            "decisiva": (dv := decisiva(m)) and dv["id"],
            "divergencias": [{"etapa": d["etapa"], "data": d["data"], "vereador": vslug.get(d["vereador"]),
                              "vereador_txt": d["vereador_txt"], "painel": d["painel"], "resumo": d["resumo"]}
                             for d in m["divergencias"]],
            "analise": bool(m["analise"]), "lista": m["id"] in ids_publicas,
            "tema": m["tema"], "relevancia": m["relevancia"],
            "impacto": {k: m["impacto"][k] for k in ("faixa", "nome", "peso", "motivo", "fonte")}, "explicacao": _explicacao(m, explic),
        })
    dias = [{"data": d["data"], "sessoes": d["sessoes"], "status": d["status"],
             "materias": [m["slug"] for m in d["materias"] if m["slug"] in paginas],
             "noticias": [{"titulo": n["titulo"], "url": url_segura(n["url"]) or ""} for n in d["noticias"] if url_segura(n["url"])]} for d in b.dias]
    votacoes_json = [_ev_json(e, vslug) for e in eventos]
    reportagens = RP.exportar({m["slug"]: m for m in materias}, votacoes_json)
    pacote = {
        "meta": {"atualizado": datetime.now(timezone.utc).isoformat(timespec="minutes"), "nome_site": NOME_SITE,
                 "cidade": CIDADE, "repo": REPO, "contato": _contato(dados)},
        "vereadores": vereadores, "materias": sorted(materias, key=lambda m: (m["ultima_data"], int(m["numero"] or 0)), reverse=True),
        "votacoes": votacoes_json, "dias": dias, "reportagens": reportagens, "executivo": RP.executivo(),
        "partidos": sorted(({**{k: x for k, x in p.items() if k not in ("membros", "em_exercicio", "rachas")},
                             "membros": [vslug[k] for k in p["membros"] if k in vslug],
                             "em_exercicio": [vslug[k] for k in p["em_exercicio"] if k in vslug],
                             "rachas": [e["id"] for e in p["rachas"]]}
                            for p in b.partidos.values()), key=lambda p: (-len(p["em_exercicio"]), p["sigla"])),
    }
    (saida / "dados.json").write_text(json.dumps(pacote, ensure_ascii=False, separators=(",", ":")), "utf-8")
    if saida.resolve() == (RAIZ / "docs" / "data").resolve():
        from . import compartilhar
        compartilhar.gerar(pacote)  # paginas de previa (WhatsApp etc.) para reportagens, vereadores e projetos
    tam = (saida / "dados.json").stat().st_size // 1024
    print(f"  site: dados.json ({tam} KB), {len(vereadores)} vereadores, {len(materias)} materias, "
          f"{len(eventos)} votacoes, {len(list((saida / 'analises').glob('*.json')))} analises")
    return {"vereadores": len(vereadores), "materias": len(materias), "votacoes": len(eventos)}


gerar = exportar  # nome antigo usado no pipeline
