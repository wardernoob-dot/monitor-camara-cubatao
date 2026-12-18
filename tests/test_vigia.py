import hashlib
import json

import pytest

from camara import vigia as VG

ANTIGO = "https://www.cubatao.sp.leg.br/processo-legislativo/projetos-de-lei/arquivos/2026/PL_1-2026.pdf"
URL = "https://www.cubatao.sp.leg.br/documento/projeto-de-lei-ordinaria-no-1-2026-1000001"
URL_PDF = "https://api.ad.sistemalegislativo.com.br/api/documento-para-impressao-sem-manifesto/1000001?token=T"
PAGINA = f'<a href="{URL_PDF}">Texto Principal</a>'.encode()
PDF = b"%PDF-1.4 conteudo original"
SHA = hashlib.sha256(PDF).hexdigest()


class Resp:
    def __init__(self, url, status=200, corpo=b"", headers=None):
        self.url, self.status_code, self._corpo, self.headers = url, status, corpo, headers or {}
        self.text = corpo.decode("latin-1")

    def iter_content(self, n):
        for i in range(0, len(self._corpo), n):
            yield self._corpo[i:i + n]


class Sessao:
    """Responde por prefixo de URL; guarda as chamadas."""
    def __init__(self, rotas):
        self.rotas, self.chamadas, self.headers, self.hooks = rotas, [], {}, {}

    def get(self, url, **kw):
        self.chamadas.append(url)
        for prefixo, resp in self.rotas.items():
            if url.startswith(prefixo):
                return resp(url) if callable(resp) else resp
        raise AssertionError(f"chamada inesperada: {url}")


def _dados(tmp_path):
    (tmp_path / "indice.json").write_text(json.dumps({URL: {"url": URL, "sha256": SHA, "titulo": "PL 1/2026",
                                                            "baixado_em": "2026-11-20T10:00:00+00:00"}}), "utf-8")
    return tmp_path


@pytest.fixture
def arquivavel(monkeypatch):
    """O Wayback so guarda endereco fixo de PDF. Hoje nenhum da Camara e assim; a conferencia segue testada."""
    monkeypatch.setattr(VG.LS, "eh_documento", lambda u: False)


def test_arquiva_e_confere_o_sha(tmp_path, arquivavel):
    snap = f"https://web.archive.org/web/20261124120000/{URL}"
    wb = Sessao({
        "https://web.archive.org/save/": Resp(snap),
        "https://web.archive.org/web/20261124120000id_/": lambda u: Resp(u, corpo=PDF),
    })
    v = VG.Vigia(_dados(tmp_path), sessao_camara=Sessao({}), sessao_wayback=wb, dormir=lambda s: None)
    assert v.arquivar() == [URL]
    reg = json.loads((tmp_path / "arquivo.json").read_text("utf-8"))[URL]
    assert reg["wayback"] == snap and reg["confere"] is True and reg["sha256"] == SHA
    # segunda rodada: ja tem copia conferida do mesmo sha, nao pede de novo
    wb.chamadas.clear()
    assert VG.Vigia(tmp_path, sessao_camara=Sessao({}), sessao_wayback=wb, dormir=lambda s: None).arquivar() == []
    assert wb.chamadas == []


def test_copia_diferente_nao_conta_como_conferida(tmp_path, arquivavel):
    snap = f"https://web.archive.org/web/20261124120000/{URL}"
    wb = Sessao({"https://web.archive.org/save/": Resp(snap),
                 "https://web.archive.org/web/20261124120000id_/": lambda u: Resp(u, corpo=b"outro arquivo")})
    v = VG.Vigia(_dados(tmp_path), sessao_camara=Sessao({}), sessao_wayback=wb, dormir=lambda s: None)
    v.arquivar()
    assert json.loads((tmp_path / "arquivo.json").read_text("utf-8"))[URL]["confere"] is False
    assert any("difere" in a for a in v.avisos)


def test_wayback_redirecionando_pra_fora_vira_aviso(tmp_path, arquivavel):
    wb = Sessao({"https://web.archive.org/save/": Resp("https://malicioso.example/x")})
    v = VG.Vigia(_dados(tmp_path), sessao_camara=Sessao({}), sessao_wayback=wb, dormir=lambda s: None)
    assert v.arquivar() == []
    assert any("falhou" in a for a in v.avisos)


def test_vigia_registra_sumiu_e_mudou_uma_vez(tmp_path):
    _dados(tmp_path)
    estado = {"pagina": Resp(URL, corpo=PAGINA), "pdf": Resp(URL_PDF, corpo=PDF)}
    camara = Sessao({URL: lambda u: estado["pagina"], URL_PDF: lambda u: estado["pdf"]})
    novo = lambda: VG.Vigia(tmp_path, sessao_camara=camara, sessao_wayback=Sessao({}), dormir=lambda s: None)
    assert novo().conferir() == []                                   # igual ao coletado
    estado["pdf"] = Resp(URL_PDF, corpo=b"%PDF trocado")
    ev = novo().conferir()
    assert [e["tipo"] for e in ev] == ["mudou"] and ev[0]["sha256_coletado"] == SHA
    assert novo().conferir() == []                                   # mesmo estado: nao repete o evento
    estado["pagina"] = Resp(URL, status=404)
    assert [e["tipo"] for e in novo().conferir()] == ["sumiu"]
    hist = json.loads((tmp_path / "vigia.json").read_text("utf-8"))[URL]["historico"]
    assert [h["tipo"] for h in hist] == ["mudou", "sumiu"]


def test_rodar_nunca_levanta(tmp_path, monkeypatch):
    def quebra(*a, **k):
        raise RuntimeError("sem rede")
    monkeypatch.setattr(VG.Vigia, "__init__", quebra)
    r = VG.rodar(tmp_path)
    assert r["arquivados"] == [] and "sem rede" in r["avisos"][0]


def test_pagina_no_lugar_do_pdf_nao_vira_mudou(tmp_path):
    camara = Sessao({URL: Resp(URL, corpo=b"<!doctype html><title>Documentos</title>")})
    v = VG.Vigia(_dados(tmp_path), sessao_camara=camara, sessao_wayback=Sessao({}), dormir=lambda s: None)
    assert v.conferir() == []
    reg = json.loads((tmp_path / "vigia.json").read_text("utf-8"))[URL]
    assert reg["estado"] == "nao_e_pdf" and reg["historico"] == []
    assert any("nao entrega mais um PDF" in a for a in v.avisos)


def test_alertas_ignora_o_mesmo_arquivo_em_varios_enderecos():
    def reg(tipo, sha):
        return {"estado": tipo, "historico": [{"tipo": tipo, "quando": "2026-12-17", "sha256_agora": sha}]}
    vigia = {"a": reg("mudou", "x"), "b": reg("mudou", "x"), "c": reg("mudou", "y"), "d": reg("sumiu", None),
             "e": reg("sumiu", None), "f": {"estado": "igual", "historico": []}}
    assert set(VG.alertas(vigia)) == {"c", "d", "e"}


def test_endereco_do_site_antigo_nao_e_mais_visitado(tmp_path):
    (tmp_path / "indice.json").write_text(json.dumps({ANTIGO: {"url": ANTIGO, "sha256": SHA, "titulo": "PL 1/2026"}}), "utf-8")
    camara, wb = Sessao({}), Sessao({})
    v = VG.Vigia(tmp_path, sessao_camara=camara, sessao_wayback=wb, dormir=lambda s: None)
    assert v.conferir() == [] and v.arquivar() == []
    assert camara.chamadas == [] and wb.chamadas == []
