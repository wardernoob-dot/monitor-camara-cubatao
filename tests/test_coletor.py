"""Teste ponta a ponta do coletor com um 'site falso' que devolve paginas reais do site novo da Camara."""
import io
import json
from pathlib import Path

import pytest

from camara import coletor as C
from camara import legisoft as LS
from camara.processar import processar

FX = Path(__file__).parent / "fixtures"
B = C.BASE


def _pdf(texto: str) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    fonte = "Helvetica"
    for cand in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"]:
        if Path(cand).exists():
            pdfmetrics.registerFont(TTFont("DV", cand))
            fonte = "DV"
            break
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for linha in texto.split("\n"):
        if y < 40:
            c.showPage()
            y = 800
        c.setFont(fonte, 9)
        c.drawString(30, y, linha)
        y -= 12
    c.save()
    return buf.getvalue()


def _html(nome: str) -> str:
    return (FX / "legisoft" / f"{nome}.html").read_text("utf-8")


class Resp:
    def __init__(self, url, status, ctype, body):
        self.url, self.status_code = url, status
        self.headers = {"content-type": ctype}
        self.content = body if isinstance(body, bytes) else body.encode()
        self.text = body if isinstance(body, str) else ""


class SiteFalso:
    """Paginas reais do site novo (tests/fixtures/legisoft), com o PDF no outro dominio e token no link."""
    def __init__(self):
        self.headers = {}
        self.chamadas = []
        api = f"https://{LS.HOST_PDF}/api/documento-para-impressao-sem-manifesto"
        doc = B + "/documento"
        self.rotas = {LS.url_listagem(s): "<html></html>" for ss in LS.SUBTIPOS.values() for s in ss}
        self.rotas |= {
            LS.url_listagem("ata-29"): _html("lista_resumo"),
            LS.url_listagem("pauta-1"): _html("lista_pauta"),
            LS.url_listagem("projeto-de-lei-ordinaria-19"): _html("lista_pl"),
            f"{doc}/resumo-da-sessao-ordinaria-no-42-2026-1000170": _html("doc_resumo42"),
            f"{doc}/projeto-de-lei-ordinaria-no-110-2026-1000286": _html("doc_pl110"),
            f"{doc}/projeto-de-lei-ordinaria-no-107-2026-1000118": _html("doc_pl98"),  # pagina sem PDF
            f"{api}/1000170?token=TOKEN": _pdf((FX / "ord42_2026.txt").read_text("utf-8")),
            f"{api}/1000286?token=TOKEN": _pdf("PROJETO DE LEI 110/2026\nTexto do projeto"),
        }

    def get(self, url, timeout=None):
        self.chamadas.append(url)
        body = self.rotas.get(url)
        if body is None:
            return Resp(url, 404, "text/html", "nao achei")
        return Resp(url, 200, "application/pdf" if isinstance(body, bytes) else "text/html; charset=utf-8", body)


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(C, "INTERVALO_S", 0)
    return SiteFalso()


def test_coleta_e_processamento_ponta_a_ponta(tmp_path, site, capsys):
    novos = C.Coletor(tmp_path, desde=2026, sessao=site).coletar(("resumo", "projetos"))
    assert sorted(n["titulo"][:45] for n in novos) == ["AUTORIZA A CESSÃO DE USO DOS IMÓVEIS PÚBLICO ",
                                                       "RESUMO DA 42ª SESSÃO ORDINÁRIA - 08/12/2026"]
    # documento importado do site antigo nao e aberto; o indice guarda o endereco fixo, nunca o token
    assert not any("no-100-2026" in u or "ata-de-reuniao" in u for u in site.chamadas)
    indice = (tmp_path / "indice.json").read_text("utf-8")
    assert "token" not in indice and B + "/documento/projeto-de-lei-ordinaria-no-110-2026-1000286" in indice
    assert "TOKEN" not in capsys.readouterr().out

    # segunda rodada: nada novo e nenhum PDF baixado de novo
    site.chamadas.clear()
    assert C.Coletor(tmp_path, desde=2026, sessao=site).coletar(("resumo", "projetos")) == []
    assert not any(LS.HOST_PDF in u for u in site.chamadas)

    rel = processar(tmp_path)
    assert rel["sessoes"] == 1 and rel["avisos"] == []
    sessao = json.loads((tmp_path / "sessoes" / "2026-12-08_ordin_42.json").read_text("utf-8"))
    plc91 = next(i for i in sessao["itens"] if i.get("numero") == "91/2026")
    assert plc91["votacoes"][0]["turno"] == "1a_discussao" and plc91["resultado"] == "aprovado"


def test_redirecionamento_para_fora_e_bloqueado(tmp_path):
    for destino in ("https://evil.com/x", "http://169.254.169.254/", "https://www.cubatao.sp.leg.br.evil.com/"):
        r = Resp(B + "/documentos", 302, "text/html", "")
        r.headers["location"] = destino
        with pytest.raises(ValueError):
            C._bloquear_redirect_externo(r)
    with pytest.raises(ValueError):
        C.Coletor(tmp_path, sessao=SiteFalso())._get("https://evil.com/x.pdf")


_OCR_RESUMO = """RESUMO DA 1ª SESSÃO ORDINÁRIA, DO 2° ANO
LEGISLATIVO, DA 19ª LEGISLATURA,
REALIZADA NO DIA 03 DE FEVEREIRO DE 2026.
Início às 15h29min.
PRESIDÊNCIA: JAIR FERREIRA LUCAS
LISTA DE PRESENÇA DOS SENHORES VEREADORES
EDSON MENEZES MOTA SIM
JAIR FERREIRA LUCAS SIM
MARCOS ROBERTO SILVA JUSTIFICADA
O Vereador Roniele Martins da Silva solicitou obstrução da Sessão em nome da bancada do PSD.
A presente Sessão Ordinária foi encerrada antes do horário regimental, por falta de "quórum" regimental.
A Sessão foi encerrada às 15h32min.
Divisão Legislativa, 05 de fevereiro de 2026.
"""


def _dados_resumo_escaneado(tmp_path, com_ocr):
    (tmp_path / "texto").mkdir()
    sha = "ab" * 32
    meta = {"url": "https://x/resumo.pdf", "titulo": "RESUMO DA 1ª SESSÃO ORDINÁRIA - 03/02/2026", "secao": "resumo",
            "sha256": sha, "paginas": 2, "precisa_ocr": True}
    (tmp_path / "indice.json").write_text(json.dumps({meta["url"]: meta}), "utf-8")
    (tmp_path / "texto" / f"{sha}.txt").write_text("", "utf-8")
    if com_ocr:
        (tmp_path / "texto" / f"{sha}.ocr.txt").write_text(_OCR_RESUMO, "utf-8")
    return meta


def test_resumo_escaneado_sem_ocr_conferido_fica_de_fora(tmp_path):
    meta = _dados_resumo_escaneado(tmp_path, com_ocr=False)
    rel = processar(tmp_path)
    assert rel["sessoes"] == 0 and rel["precisa_ocr"] == [meta["titulo"]] and rel["via_ocr"] == []


def test_resumo_escaneado_com_ocr_conferido_entra_marcado(tmp_path):
    meta = _dados_resumo_escaneado(tmp_path, com_ocr=True)
    rel = processar(tmp_path)
    assert rel["sessoes"] == 1 and rel["precisa_ocr"] == [] and rel["via_ocr"] == [meta["titulo"]]
    assert rel["avisos"] == []  # o aviso diario do robo so olha avisos/precisa_ocr
    sessao = json.loads((tmp_path / "sessoes" / "2026-02-03_ordin_01.json").read_text("utf-8"))
    assert sessao["transcrito_por_ocr"] is True and sessao["itens"] == []
    assert sorted(sessao["presenca"].values()) == ["justificada", "sim", "sim"]
    assert sessao["sessao"]["fim"] == "15:32"


def test_secao_sem_documento_vira_aviso(tmp_path, monkeypatch, site):
    from camara.__main__ import avisar_site_da_camara

    site.rotas[LS.url_listagem("ata-29")] = "<html><body><p>site mudou de novo</p></body></html>"
    c = C.Coletor(tmp_path, sessao=site)
    c.coletar(("resumo", "pauta"))
    assert c.secoes_vazias == ["resumo (ata-29)"]
    saida = tmp_path / "saida.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saida))
    avisar_site_da_camara([])
    assert not saida.exists()
    avisar_site_da_camara(c.secoes_vazias + ["noticias"])
    assert saida.read_text("utf-8") == "site_da_camara=resumo (ata-29), noticias\n"
