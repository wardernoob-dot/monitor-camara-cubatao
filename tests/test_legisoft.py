"""Leitura das paginas do site novo da Camara (paginas reais em tests/fixtures/legisoft, sem token)."""
from pathlib import Path

import pytest

from camara import analise as A
from camara import legisoft as LS

FX = Path(__file__).parent / "fixtures" / "legisoft"


def _h(nome):
    return (FX / f"{nome}.html").read_text("utf-8")


def test_listagem_separa_o_que_veio_do_site_antigo():
    itens = LS.listar(_h("lista_pl"))
    assert [(i.titulo[-11:], i.data, i.importado) for i in itens[:3]] == [
        ("Nº 110/2026", "2026-12-16", False), ("Nº 107/2026", "2026-12-14", False), ("Nº 100/2026", "2026-11-13", True)]
    assert itens[0].url == LS.BASE + "/documento/projeto-de-lei-ordinaria-no-110-2026-1000286"
    assert itens[0].descricao.startswith("AUTORIZA A CESSÃO DE USO")


def test_titulos_no_formato_do_indice():
    resumo, ata = LS.listar(_h("lista_resumo"))[:2]
    assert LS.titulo_indice("resumo", resumo) == "RESUMO DA 42ª SESSÃO ORDINÁRIA - 08/12/2026"
    assert LS.titulo_indice("resumo", ata) is None
    assert [LS.titulo_indice("pauta", i) for i in LS.listar(_h("lista_pauta"))[:3]] == [
        "PAUTA DA 43ª SESSÃO ORDINÁRIA", "PAUTA DA 42ª SESSÃO ORDINÁRIA", "PAUTA DA 34ª SESSÃO EXTRAORDINÁRIA"]


def test_link_do_pdf():
    u = LS.link_pdf(_h("doc_pl110"))
    assert u == f"https://{LS.HOST_PDF}/api/documento-para-impressao-sem-manifesto/1000286?token=TOKEN"
    assert LS.sem_token(f"erro em {u}").endswith("token=...")
    assert LS.link_pdf(_h("doc_pl98")) is None  # importado: sem PDF
    assert LS.link_pdf('<a href="https://evil.com/api/documento-para-impressao/1?token=x">PDF</a>') is None


def test_endereco_do_projeto():
    doc = LS.BASE + "/documento/"
    assert A.url_projeto(doc + "projeto-de-lei-ordinaria-no-110-2026-1000286") == ("PL", "110", "2026")
    assert A.url_projeto(doc + "projeto-de-lei-complementar-no-109-2026-1000242") == ("PLC", "109", "2026")
    # despacho que cita o projeto no endereco nao e o projeto
    assert A.url_projeto(doc + "despacho-legislativo-no-2-2026-do-projeto-de-lei-ordinaria-no-110-2026-1000335") is None
    # endereco do site antigo continua valendo
    assert A.url_projeto(LS.BASE + "/processo-legislativo/projetos-de-lei/arquivos/copy3_of_2025/pl-98.2026") == ("PL", "98", "2026")


def test_veto_na_listagem_geral():
    def item(titulo, desc):
        return LS.Item(LS.BASE + "/documento/x-1", titulo, desc, "2026-12-20", False)
    assert LS.eh_veto(item("Veto Nº 5/2026", "VETO TOTAL AO PROJETO DE LEI Nº 72/2026"))
    assert LS.eh_veto(item("Ofício Nº 150/2026", "VETO PARCIAL AO PROJETO DE LEI Nº 72/2026"))
    assert not LS.eh_veto(item("Projeto de Lei Ordinária Nº 111/2026", "VETO AO FUMO EM PRAÇAS"))
    assert not LS.eh_veto(item("Despacho Legislativo Nº 1/2026", "ENCAMINHA O PROJETO"))


def test_noticias():
    urls = LS.listar_noticias(_h("lista_noticias"))
    assert len(urls) == 3 and urls[1].endswith("-2027-1000003")  # as de numero 500000 vieram do site antigo
    n = LS.ler_noticia(_h("noticia_loa"))
    assert n["titulo"] == "Câmara aprova projeto da Lei Orçamentária Anual para 2027" and n["publicado"] == "2026-12-16"
    linhas = n["texto"].split("\n")
    assert len(linhas) == 5 and linhas[0].startswith("A Câmara aprovou ontem (15/12)") and "Reprodução" not in n["texto"]
    with pytest.raises(ValueError):
        LS.ler_noticia("<html><h1>outra coisa</h1></html>")


def test_hosts():
    assert LS.host_permitido(LS.BASE + "/documentos") and LS.host_permitido(f"https://{LS.HOST_PDF}/api/x")
    for u in ("http://169.254.169.254/", "https://www.cubatao.sp.leg.br.evil.com/", "https://evil.com/", "", None):
        assert not LS.host_permitido(u)
