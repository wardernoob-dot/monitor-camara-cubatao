"""Leitura do site da Camara no sistema Legisoft (no ar desde 15/12/2026; antes era Plone).

- Listagem: /documentos/tipo:legislativo-2/subtipo:<slug>-<id>[/ordem:.../page:N], 20 por pagina, mais novo primeiro.
- Documento: /documento/<slug>-<id>. Esse endereco e fixo e e o que vai pro indice e pro site.
- PDF: link "Texto Principal" da pagina do documento, em api.ad.sistemalegislativo.com.br, com um token que vence
  em horas. Por isso o endereco do PDF e relido a cada download e nunca e gravado nem impresso no log.

O que veio do site antigo aparece na listagem sem numero de protocolo e sem PDF: ja foi coletado na epoca e fica de
fora. So le pagina publica, com User-Agent identificado e uma requisicao por vez.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

BASE = "https://www.cubatao.sp.leg.br"
HOST = "www.cubatao.sp.leg.br"
HOST_PDF = "api.ad.sistemalegislativo.com.br"
HOSTS = {HOST, HOST_PDF}
LEGISLATIVO = "/documentos/tipo:legislativo-2"
ORDEM = "/ordem:Documento.is_protocolado_data%20DESC%2CDocumento.numero%20DESC"
# a pasta 'ata-29' traz os resumos de sessao; 'pauta-1' traz ordinaria e extraordinaria
SUBTIPOS = {
    "resumo": ("ata-29",),
    "pauta": ("pauta-1",),
    "projetos": ("projeto-de-lei-ordinaria-19", "projeto-de-lei-complementar-18", "projeto-de-resolucao-20",
                 "projeto-de-decreto-legislativo-16", "projeto-de-emenda-a-lei-organica-17"),
}
TIPO_SLUG = {"projeto-de-lei-ordinaria": "PL", "projeto-de-lei-complementar": "PLC", "projeto-de-resolucao": "PR",
             "projeto-de-decreto-legislativo": "PDL", "projeto-de-emenda-a-lei-organica": "PELOM"}

_RE_DOC = re.compile(r"^/documento/[a-z0-9-]+-\d+$")
_RE_PROJ = re.compile(rf"/documento/({'|'.join(TIPO_SLUG)})-no-0*(\d{{1,4}})-(\d{{4}})-\d+$")
_RE_NOTICIA = re.compile(r"^/noticia/[a-z0-9-]+-(\d+)$")
_RE_SESSAO = re.compile(r"(\d{1,3})\s*[ªa]\s+Sess[ãa]o\s+(Ordin[áa]ria|Extraordin[áa]ria)", re.I)
_RE_NUM = re.compile(r"N[º°o]\s*0*(\d{1,4})/(\d{4})")
_RE_DATA = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
ID_PRIMEIRA_NOTICIA_NOVA = 1_000_000  # abaixo disso foi importada do site antigo (ja coletada pelo RSS)


@dataclass
class Item:
    url: str
    titulo: str            # "Projeto de Lei Ordinária Nº 110/2026"
    descricao: str         # ementa
    data: str | None       # data do protocolo, AAAA-MM-DD
    importado: bool        # veio do site antigo, sem PDF
    sessao: str = ""       # "Ref.: 42ª Sessão Ordinária ... (08/12/2026)"


def host_permitido(url: str | None) -> bool:
    p = urlparse(str(url or ""))
    return p.scheme == "https" and p.hostname in HOSTS


def eh_captcha(url: str | None) -> bool:
    """A Camara desvia o servidor do GitHub pra /captcha (visto desde 15/12/2026). Quem le isso para, nao insiste."""
    p = urlparse(str(url or ""))
    return p.hostname == HOST and p.path.rstrip("/") == "/captcha"


def eh_documento(url: str | None) -> bool:
    p = urlparse(url or "")
    return p.hostname == HOST and bool(_RE_DOC.match(p.path))


def endereco_antigo(url: str | None) -> bool:
    """PDF do site antigo (Plone): o endereco hoje cai numa listagem, entao nao da mais pra conferir."""
    return urlparse(url or "").path.startswith("/processo-legislativo/")


def projeto_da_url(url: str) -> tuple[str, str, str] | None:
    """/documento/projeto-de-lei-ordinaria-no-110-2026-1000286 -> ("PL", "110", "2026")."""
    m = _RE_PROJ.search(url or "")
    return (TIPO_SLUG[m.group(1)], m.group(2), m.group(3)) if m else None


def url_listagem(subtipo: str | None, pagina: int = 1) -> str:
    u = BASE + LEGISLATIVO + (f"/subtipo:{subtipo}" if subtipo else "")
    return u if pagina == 1 else f"{u}{ORDEM}/page:{pagina}"


def _txt(no) -> str:
    return re.sub(r"\s+", " ", no.get_text(" ", strip=True)).strip() if no else ""


def listar(html: str) -> list[Item]:
    out = []
    for li in BeautifulSoup(html, "html.parser").select("ul.list-documentos > li"):
        a = li.select_one('a[href^="/documento/"]')
        if not a or not _RE_DOC.match(a["href"].strip()):
            continue
        sub = _txt(li.select_one(".sub-title"))
        m = _RE_DATA.search(sub)
        out.append(Item(url=urljoin(BASE, a["href"].strip()), titulo=_txt(li.select_one(".title-link")),
                        descricao=_txt(li.select_one(".document-desc")),
                        data=f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None,
                        importado=not re.match(r"Protocolo:\s*\d", sub),
                        sessao=_txt(li.select_one(".sessao-relacionada"))))
    return out


def titulo_indice(secao: str, it: Item) -> str | None:
    """Titulo no mesmo formato do site antigo (processar.py le a data dele). None = nao e documento da secao."""
    if secao == "projetos":
        return it.descricao or it.titulo
    if secao == "resumo" and not it.titulo.lower().startswith("resumo da sess"):
        return None  # a mesma pasta tem ata de reuniao de comissao
    ms = _RE_SESSAO.search(it.sessao) or _RE_SESSAO.search(it.descricao)
    if ms:
        num, tipo = ms.group(1), ms.group(2).upper()
    elif mn := _RE_NUM.search(it.titulo):
        num, tipo = mn.group(1), "EXTRAORDINÁRIA" if "extraordin" in it.titulo.lower() else "ORDINÁRIA"
    else:
        return None
    if secao == "pauta":
        return f"PAUTA DA {num}ª SESSÃO {tipo}"
    md = _RE_DATA.search(it.sessao)
    return f"RESUMO DA {num}ª SESSÃO {tipo}" + (f" - {md.group(0)}" if md else "")


def eh_veto(it: Item) -> bool:
    """Oficio de veto: o site novo nao tem menu de vetos, entao ele e achado na listagem geral."""
    t = it.titulo.lower()
    return not t.startswith("projeto") and bool(
        re.match(r"veto\b", t) or re.match(r"veto\s+(integral|parcial|total)\b", it.descricao.lower()))


def link_pdf(html: str) -> str | None:
    """Endereco (com token temporario) do PDF "Texto Principal"."""
    for a in BeautifulSoup(html, "html.parser").select("a[href]"):
        p = urlparse(a["href"].strip())
        if p.scheme == "https" and p.hostname == HOST_PDF and p.path.startswith("/api/documento-para-impressao"):
            return a["href"].strip()
    return None


def sem_token(texto: object) -> str:
    return re.sub(r"token=[^&\s'\")]+", "token=...", str(texto))


# ---------------------------------------------------------------- noticias

def listar_noticias(html: str) -> list[str]:
    """Enderecos das noticias publicadas ja no site novo, na ordem da pagina."""
    out = []
    for a in BeautifulSoup(html, "html.parser").select('a[href^="/noticia/"]'):
        m = _RE_NOTICIA.match(a["href"].strip())
        u = urljoin(BASE, a["href"].strip())
        if m and int(m.group(1)) >= ID_PRIMEIRA_NOTICIA_NOVA and u not in out:
            out.append(u)
    return out


def ler_noticia(html: str) -> dict:
    """{titulo, publicado (AAAA-MM-DD), texto com um paragrafo por linha}. ValueError se a pagina nao tiver isso."""
    s = BeautifulSoup(html, "html.parser")
    corpo, caixa = s.select_one("#text-noticia"), s.select_one("#content-noticias")
    titulo = _txt(s.select_one("h1.new-title"))
    m = re.search(r"Publicado\s*(\d{2})/(\d{2})/(\d{4})", _txt(caixa))
    if not (corpo and titulo and m):
        raise ValueError("pagina de noticia sem titulo, data ou texto")
    for x in corpo.select(".new-box-authors, script, style"):
        x.decompose()
    # o texto vem num <p> so, com <br> entre os paragrafos; quebra de linha do fonte nao e paragrafo
    for no in corpo.find_all(string=True):
        no.replace_with(re.sub(r"\s+", " ", no))
    for br in corpo.find_all("br"):
        br.replace_with("\n")
    for p in corpo.find_all(["p", "h2", "h3", "li", "div"]):
        p.append("\n")
    linhas = [re.sub(r"\s+", " ", ln).strip() for ln in corpo.get_text("").split("\n")]
    return {"titulo": titulo, "publicado": date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat(),
            "texto": "\n".join(ln for ln in linhas if ln)}
