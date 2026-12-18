import json

import pytest

from camara import coletor as C
from camara import legisoft as LS
from camara import noticias as N
from camara.importar import ficha, importar
from tests.test_coletor import Resp, _pdf

DOC = LS.BASE + "/documento/"
RESUMO = {"url": DOC + "resumo-da-sessao-ordinaria-no-42-2026-1000170", "subtipo": "Resumo da Sessão - Ordinária",
          "numero": "42", "ano": "2026", "data_sessao": "2026-12-08"}


def test_ficha():
    assert ficha(RESUMO) == {"url": RESUMO["url"], "titulo": "RESUMO DA 42ª SESSÃO ORDINÁRIA - 08/12/2026", "secao": "resumo"}
    p = ficha({"url": DOC + "pauta-extraordinaria-no-36-2026-1000213", "subtipo": "Pauta Extraordinária", "numero": 36, "ano": 2026})
    assert p["titulo"] == "PAUTA DA 36ª SESSÃO EXTRAORDINÁRIA" and p["secao"] == "pauta"
    for ruim in ({**RESUMO, "url": "https://evil.com/documento/x-1"}, {**RESUMO, "numero": "41"},
                 {**RESUMO, "data_sessao": ""}, {**RESUMO, "subtipo": "Indicação"}):
        with pytest.raises(ValueError):
            ficha(ruim)


def test_importa_e_recusa(tmp_path):
    ent, dados = tmp_path / "entrada", tmp_path / "data"
    ent.mkdir()
    (ent / "1000170.json").write_text(json.dumps(RESUMO), "utf-8-sig")  # o PowerShell grava com BOM
    (ent / "1000170.pdf").write_bytes(_pdf("RESUMO DA 42"))
    (ent / "999.json").write_text(json.dumps(RESUMO), "utf-8")           # id que nao e o do endereco
    (ent / "1000213.json").write_text(json.dumps({"url": DOC + "pauta-extraordinaria-no-36-2026-1000213",
                                                  "subtipo": "Pauta Extraordinária", "numero": 36, "ano": 2026}), "utf-8")
    (ent / "1000213.pdf").write_bytes(b"<html>captcha</html>")
    rel = importar(ent, dados)
    assert rel["novos"] == ["RESUMO DA 42ª SESSÃO ORDINÁRIA - 08/12/2026"] and len(rel["recusados"]) == 2
    assert list(json.loads((dados / "indice.json").read_text("utf-8"))) == [RESUMO["url"]]
    assert importar(ent, dados)["novos"] == []  # rodar de novo nao duplica


class SiteComCaptcha:
    headers: dict = {}

    def __init__(self):
        self.chamadas = []

    def get(self, url, **kw):
        self.chamadas.append(url)
        r = Resp(LS.BASE + "/captcha", 200, "text/html", "Confirme que voce nao e um robo.")
        r.raise_for_status = lambda: None
        return r


def test_captcha_para_a_coleta_na_primeira_resposta(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "INTERVALO_S", 0)
    s = SiteComCaptcha()
    c = C.Coletor(tmp_path, sessao=s)
    assert c.coletar() == [] and c.secoes_vazias == ["captcha"] and len(s.chamadas) == 1
    rel = N.coletar(tmp_path, http=SiteComCaptcha(), apel={"x": "y"})
    assert "captcha" in rel["erros"][0]
