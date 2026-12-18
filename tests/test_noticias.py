from camara import validacao as V
from camara.noticias import extrair

APEL = dict(V.APELIDOS_EXTRA, **{"batore": "jose elan dos santos gomes", "xuxa": "daniel barbosa de assis silva",
                                 "marcinho": "marcio silva nascimento", "cleber do cavaco": "joemerson alves de souza",
                                 "afonsinho": "jose afonso"})

TEXTO = (
    "Os vereadores rejeitaram ontem (20/10), na 35ª Sessão Ordinária, o Projeto de Lei Nº 75/2026, da Prefeitura.\n"
    "O relator deu parecer desfavorável, aprovado em Plenário. Votaram a favor do parecer desfavorável os vereadores "
    "Batoré (Agir), Xuxa (PSDB) e Marcinho (PSB). Já Cléber do Cavaco (PSD) e Afonsinho (PSD) votaram contra.\n"
    "Projeto de Lei Nº 79/2026\n"
    "O Projeto de Lei Nº 79/2026 foi retirado de pauta a pedido do autor.\n"
    "Requerimento Nº 57 foi aprovado por unanimidade."
)


def test_extrair_noticia_dividida():
    e = extrair(TEXTO, "2026-10-21T12:00:00Z", APEL)
    assert e["sessao"] == {"numero": 35, "tipo": "ordinaria"} and e["data_sessao"] == "2026-10-20"
    m = {(x["tipo"], x["numero"]): x for x in e["materias"]}
    pl75 = m[("PL", "75")]
    assert pl75["resultado"] == "rejeitado"
    assert pl75["votos"] == [{"alvo": "parecer_contrario",
                              "SIM": ["jose elan dos santos gomes", "daniel barbosa de assis silva", "marcio silva nascimento"],
                              "NAO": ["joemerson alves de souza", "jose afonso"]}]
    assert m[("PL", "79")]["resultado"] == "retirado"
    assert m[("RQ", "57")]["resultado"] == "aprovado"
