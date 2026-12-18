"""Uso:
    python -m camara coletar   [--desde 2026] [--secoes resumo,pauta,projetos] [--guardar-pdf]
    python -m camara processar
    python -m camara ocr-resumos   (manual: transcreve resumos escaneados; conferir o .ocr.txt antes de commitar)
    python -m camara importar --pasta entrada   (PDFs baixados no PC; ver pc/LEIA-ME.md)
    python -m camara vigiar    (copia os PDFs no Wayback e confere se algum sumiu ou mudou no site da Camara)
    python -m camara tudo      [--desde 2026]
"""
import argparse
import os
from pathlib import Path

def avisar_site_da_camara(problemas: list[str]) -> None:
    """Secao da Camara sem nada listado nao derruba a rodada (Diario e painel seguem), mas tem que virar aviso:
    de 15 a 17/12/2026 o robo listou 0 documentos e as rodadas ficaram verdes. O coleta.yml le 'site_da_camara'."""
    if not problemas:
        return
    print(f"::warning::site da Camara sem leitura: {', '.join(problemas)}")
    if saida := os.environ.get("GITHUB_OUTPUT"):
        with open(saida, "a", encoding="utf-8") as f:
            f.write(f"site_da_camara={', '.join(problemas)}\n")


DADOS = Path(__file__).resolve().parent.parent / "data"


def main():
    ap = argparse.ArgumentParser(prog="camara")
    ap.add_argument("comando", choices=["coletar", "processar", "tudo", "ocr-resumos", "vigiar", "importar"])
    ap.add_argument("--desde", type=int, default=2026)
    ap.add_argument("--secoes", default="resumo,pauta,projetos")
    ap.add_argument("--guardar-pdf", action="store_true")
    ap.add_argument("--pasta", type=Path, default=Path("entrada"))
    ap.add_argument("--dados", type=Path, default=DADOS)
    a = ap.parse_args()
    problemas = []

    if a.comando == "ocr-resumos":
        from .analise import transcrever_resumos

        r = transcrever_resumos(a.dados)
        print("transcritos:", *r["transcritos"], sep="\n  ")
        print("ja existiam:", *r["ja_existiam"], sep="\n  ")
        print("falhas:", *r["falhas"], sep="\n  ")
        print("Confira cada data/texto/<sha>.ocr.txt contra o PDF antes de commitar.")
        return

    if a.comando == "importar":
        from .importar import importar

        importar(a.pasta, a.dados)
        return

    if a.comando in ("coletar", "tudo"):
        from .coletor import Coletor

        c = Coletor(a.dados, desde=a.desde, guardar_pdf=a.guardar_pdf)
        novos = c.coletar(tuple(a.secoes.split(",")))
        print(f"{len(novos)} documento(s) novo(s)")
        problemas += c.secoes_vazias

    if a.comando in ("vigiar", "tudo"):
        # copia publica no Wayback + confere se algum PDF ja coletado sumiu ou mudou (nunca derruba a rodada)
        from .vigia import rodar as vigiar

        rv = vigiar(a.dados)
        print(f"{len(rv['arquivados'])} documento(s) arquivado(s) no Wayback; {len(rv['eventos'])} mudanca(s) no site da Camara")
        for ev in rv["eventos"]:
            print(f"  ! {ev['tipo']}: {ev['titulo']} ({ev['url']})")
        for av in rv["avisos"][:10]:
            print(f"  ! {av}")

    if a.comando in ("processar", "tudo"):
        from .processar import processar

        rel = processar(a.dados)
        print(f"{rel['sessoes']} sessoes | {rel['itens']} itens | {rel['votos']} votos individuais")
        if rel["via_ocr"]:
            print("lidos de transcricao OCR conferida:", *rel["via_ocr"], sep="\n  ")
        if rel["precisa_ocr"]:
            print("precisam de OCR:", *rel["precisa_ocr"], sep="\n  ")
        if rel["avisos"]:
            print(f"{len(rel['avisos'])} aviso(s):", *rel["avisos"][:30], sep="\n  ")

        from .videos import identificar_pendentes, limpar_falsos, processar_videos, validar_todas

        rv = processar_videos(a.dados)
        print(f"{rv['processados']} transmissao(oes) lida(s) no painel; {len(rv['erros'])} erro(s)")

        if n := limpar_falsos(a.dados):
            print(f"{n} falso(s) positivo(s) do painel removido(s)")
        ri = identificar_pendentes(a.dados)
        print(f"cabecalhos: {ri['identificadas']}/{ri['votacoes']} votacao(oes) identificada(s); {len(ri['erros'])} erro(s)")
        validar_todas(a.dados)

        from .consolidar import consolidar_tudo
        from .noticias import coletar as coletar_noticias

        if any(e.startswith("lista") for e in coletar_noticias(a.dados)["erros"]):
            problemas.append("noticias")

        from .diario import coletar as coletar_diario

        coletar_diario(a.dados)

        consolidar_tudo(a.dados)

        from .analise import analisar_tudo, analisar_vetos, transcrever_projetos
        from .site import montar
        from .vetos import oficios

        base = montar(a.dados)
        sem_autor = {m["slug"] for m in base.materias.values() if m["autoria"] == "Autoria não identificada"}
        if transcrever_projetos(a.dados, sem_autor)["transcritos"]:
            base = montar(a.dados)
        assuntos = {(m["tipo"], m["numero"], m["ano"]): m["assunto"] or "" for m in base.materias.values()
                    if m["numero"] and m["ano"]}
        analisar_vetos(a.dados, oficios(a.dados, assuntos))
        from .posts import gerar_tudo as gerar_posts

        analisar_tudo(a.dados)
        gerar_posts(a.dados)

        from .site import gerar as gerar_site

        gerar_site(a.dados)

    avisar_site_da_camara(problemas)


if __name__ == "__main__":
    main()
