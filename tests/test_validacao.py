import json

from pathlib import Path

import numpy as np
from PIL import Image

from camara import painel as P
from camara import validacao as V
from camara.cabecalho import interpretar

FIX = Path(__file__).parent / "fixtures"

PAUTA = (
    "PAUTA PARA A 36ª SESSÃO ORDINÁRIA DO DIA 27 DE OUTUBRO DE 2026. "
    "1º PROC. Nº 300/2026 ESPÉCIE: PROJETO DE LEI Nº 22/2026 AUTORIA: RONALDO ARAÚJO QUEIROZ ASSUNTO: X. "
    "2º PROC. Nº 400/2026 ESPÉCIE: PROJETO DE LEI Nº 38/2026 AUTORIA: DANIEL BARBOSA DE ASSIS SILVA ASSUNTO: Y. "
    "3º PROC. Nº 10/2026 ESPÉCIE: OFÍCIO Nº 41/2026/SEJUR AUTORIA: PREFEITO MUNICIPAL "
    "ASSUNTO: VETO PARCIAL AO PROJETO DE LEI Nº 60/2025 QUE DISPOE"
)
APEL = {"xuxa": "daniel barbosa de assis silva", **V.APELIDOS_EXTRA}


def cands():
    return V.candidatos([PAUTA])


def test_candidatos_da_pauta():
    c = {(x["tipo"], x["numero"]) for x in cands()}
    assert c == {("PL", "22"), ("PL", "38"), ("VETO", "60")}


def test_confirma_e_corrige():
    assert V.validar(interpretar("PL nº 22/2026 - 1ª Discussão"), cands(), APEL)["status"] == "confirmado_pauta"
    r = V.validar(interpretar("PL nº 30/2026 - 1ª Discussão - Autor: Vereador Xuxa"), cands(), APEL)
    assert (r["status"], r["numero"], r["numero_lido"]) == ("corrigido_pauta", "38", "30")
    r = V.validar(interpretar("PL nº 99/2026 - 1ª Discussão"), cands(), APEL)
    assert r["status"] == "nao_confirmado"
    assert V.validar(interpretar("RQ nº 57/2026 - Autor: X"), cands(), APEL)["status"] == "a_confirmar_resumo"
    assert V.validar(interpretar("Veto Parcial ao PL nº 60/2025"), cands(), APEL)["status"] == "confirmado_pauta"


def test_emenda_confere_o_projeto_emendado():
    r = V.validar(interpretar("Emenda ao PL nº 22/2026 - Autor: Vereador Tinho"), cands(), APEL)
    assert (r["status"], r["numero"]) == ("confirmado_pauta", "22")


def test_empate_desfeito_pela_votacao_seguinte():
    # "PL 28" esta a 1 digito de 22 e de 38; o projeto votado logo depois e o 38
    mats = [interpretar("PL nº 28/2026 - Parecer favorável"),
            interpretar("PL nº 30/2026 - 1ª Discussão - Autor: Vereador Xuxa")]
    r = V.validar_sessao(mats, cands(), APEL)
    assert (r[0]["status"], r[0]["numero"]) == ("corrigido_pauta", "38")
    assert "seguinte" in r[0]["motivo"]


def test_tribuna_nao_e_painel():
    falso = np.asarray(Image.open(FIX / "falso_tribuna_36a.jpg").convert("RGB")).astype(np.int16)
    assert not P.eh_painel(falso)
    bom = np.asarray(Image.open(FIX / "painel_36a_ausentes.png").convert("RGB")).astype(np.int16)
    assert P.eh_painel(bom)


def test_conferir_painel_x_resumo():
    from camara.consolidar import conferir
    painel = {"resultado": "APROVADO", "placar": {"SIM": 2, "NAO": 1},
              "votos": {"a": "SIM", "b": "SIM", "c": "NAO", "d": "BRANCO", "e": "AUSENTE"}}
    resumo = {"resultado": "aprovado", "grupos": [
        {"acao": "aprovação", "alvo": "Propositura", "vereadores": ["a", "b", "c", "d"]}]}
    tipos = sorted(d["tipo"] for d in conferir(painel, resumo))
    assert tipos == ["placar_divergente", "resumo_inclui_nao_votante", "voto_divergente"]
    resumo_ok = {"resultado": "aprovado", "grupos": [
        {"acao": "aprovação", "alvo": "Propositura", "vereadores": ["a", "b"]},
        {"acao": "rejeição", "alvo": "Propositura", "vereadores": ["c"]}]}
    assert conferir(painel, resumo_ok) == []


# ---------------------------------------------------------------- sem a pauta do dia
AUTORES = {("PL", "28", "2026"): "mesa da camara", ("PL", "29", "2026"): "washington luiz lessa de souza",
           ("PL", "39", "2026"): "ivan da silva", ("PL", "38", "2026"): "daniel barbosa de assis silva",
           ("PL", "86", "2026"): "prefeito municipal", ("PL", "110", "2026"): "cesar da silva nascimento"}


def _m(num, autor, tipo="PL"):
    return {"texto": "x", "tipo": tipo, "numero": num, "ano": "2026", "autor": autor}


def _st(mats):
    return [r and r["status"] for r in V.validar_sem_pauta(mats, AUTORES, dict(V.APELIDOS_EXTRA, xuxa="daniel barbosa de assis silva"))]


def test_sem_pauta_confirma_so_com_autor():
    assert _st([_m("38", None), _m("38", "Vereador Xuxa")]) == ["confirmado_autor"] * 2  # parecer herda do projeto
    assert _st([_m("38", None)]) == ["nao_confirmado"]
    assert _st([None, _m("999", "Vereador Xuxa")]) == [None, "nao_confirmado"]
    assert _st([{**_m("38", "Vereador Xuxa"), "ano": None}]) == ["nao_confirmado"]


def test_sem_pauta_barra_os_erros_reais_de_leitura():
    # 22/09: PL 39 do Ivan lido como 29; 27/10: PL 38 do Xuxa lido como 28
    assert _st([_m("29", None), _m("29", "Vereador Ivan Hildebrando")]) == ["nao_confirmado"] * 2
    assert _st([_m("28", None), _m("30", "Vereador Xuxa")]) == ["nao_confirmado"] * 2


def test_sem_pauta_projeto_do_prefeito_precisa_repetir():
    assert _st([_m("86", "Prefeito Municipal")]) == ["nao_confirmado"]
    assert _st([_m("86", "Prefeito Municipal"), _m("86", "Prefeito Municipal")]) == ["confirmado_autor"] * 2
    assert _st([_m("110", "Prefeito Municipal"), _m("110", None)]) == ["confirmado_autor"] * 2


def test_autores_lista_oficial_vale_mais(tmp_path):
    (tmp_path / "projetos_camara.json").write_text(json.dumps({"projetos": [
        {"subtipo": "Projeto de Lei Ordinária", "numero": "110", "ano": "2026", "autor": "César da Silva Nascimento"},
        {"subtipo": "Projeto de Lei Ordinária", "numero": "50", "ano": "2026", "autor": "Importado"},
        {"subtipo": "Indicação", "numero": "1", "ano": "2026", "autor": "X"}]}), "utf-8-sig")
    a = V.autores_dos_projetos(tmp_path, {("PL", "110", "2026"): "Mesa da Câmara", ("PL", "34", "2026"): "Cléber do Cavaco",
                                          ("PL", "35", "2026"): "Autoria não identificada"}, {"cleber do cavaco": "joemerson alves de souza"})
    assert a == {("PL", "110", "2026"): "cesar da silva nascimento", ("PL", "34", "2026"): "joemerson alves de souza"}
