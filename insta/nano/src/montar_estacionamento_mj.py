"""Monta o carrossel do estacionamento a partir das ilustracoes do Midjourney.

Uso: python insta/nano/src/montar_estacionamento_mj.py <pasta_com_node_modules_das_fontes> <pasta_saida>
Texto, votos e fotos entram por codigo; a ilustracao e so o fundo.
Votos: docs/data/dados.json, votacao id 50 (pl-190-2025, 2a discussao e redacao final, 17/03/2026).
"""
import base64
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[3]
FONTES = pathlib.Path(sys.argv[1]) / "node_modules" / "@fontsource-variable"
SAIDA = pathlib.Path(sys.argv[2])
SAIDA.mkdir(parents=True, exist_ok=True)


def b64(p: pathlib.Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


dados = json.loads((RAIZ / "docs/data/dados.json").read_text())
vot = next(v for v in dados["votacoes"] if v["id"] == 50)
assert vot["materia"] == "pl-190-2025" and vot["sim"] == 10 and vot["nao"] == 2
nomes = {v["slug"]: v["exibicao"] for v in dados["vereadores"]}
presidente = next(v["slug"] for v in dados["vereadores"] if v.get("cargo") == "presidente")
sim = sorted([s for s, x in vot["votos"].items() if x == "SIM"], key=lambda s: nomes[s])
nao = sorted([s for s, x in vot["votos"].items() if x == "NAO"], key=lambda s: nomes[s])
# Na legislatura da votacao eram 15 cadeiras: quem nao aparece na lista e nao e presidente fica "sem voto registrado".
sem_voto = ["batore", "rony-martins"]
assert not set(sem_voto) & set(vot["votos"]) and presidente not in vot["votos"]


def foto(slug: str) -> str:
    return b64(RAIZ / "docs/fotos" / f"{slug}.webp", "image/webp")


GUARA = (RAIZ / "docs/favicon.svg").read_text()
CSS = f"""
@font-face{{font-family:'Bri';src:url('{b64(FONTES/'bricolage-grotesque/files/bricolage-grotesque-latin-standard-normal.woff2','font/woff2')}') format('woff2');font-weight:200 800;font-stretch:75% 100%}}
@font-face{{font-family:'Fig';src:url('{b64(FONTES/'figtree/files/figtree-latin-wght-normal.woff2','font/woff2')}') format('woff2');font-weight:300 900}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1350px;overflow:hidden}}
body{{position:relative;font-family:'Fig';color:#1c2430;background:#fbf1e5}}
.bg{{position:absolute;inset:0;width:1080px;height:1350px}}
.marca{{position:absolute;left:72px;top:60px;display:flex;align-items:center;gap:14px;font:600 28px/1 'Fig'}}
.marca svg{{width:46px;height:46px}}
.marca small{{display:block;font:500 20px/1.2 'Fig';color:#5b6573;letter-spacing:.02em}}
h1,h2{{font-family:'Bri';font-weight:700;font-stretch:82%;letter-spacing:-.035em;line-height:.92}}
.v{{color:#d03b3b}} .az{{color:#1f6a96}} .ve{{color:#1f8f3a}}
.risco{{position:relative;white-space:nowrap}}
.risco svg{{position:absolute;left:-2%;bottom:-.16em;width:104%;height:.32em;overflow:visible}}
"""
RISCO = '<svg viewBox="0 0 100 10" preserveAspectRatio="none"><path d="M2 7 C 25 2, 55 9, 98 3" stroke="#d03b3b" stroke-width="3.2" fill="none" stroke-linecap="round"/></svg>'


def marca() -> str:
    return f'<div class="marca">{GUARA}<div>Voto a voto<small>Câmara de Cubatão</small></div></div>'


def pagina(corpo: str, fundo: str, extra_css: str = "") -> str:
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}{extra_css}</style></head><body><img class='bg' src='{fundo}'>{corpo}</body></html>"


MJ = RAIZ / "insta/nano/mj"

capa = pagina(
    f"""{marca()}
<h1 style="position:absolute;left:72px;top:168px;width:940px;font-size:122px">Vai <span class="risco v">pagar{RISCO}</span> pra<br>parar na rua.</h1>
<p style="position:absolute;left:72px;top:420px;width:760px;font:500 40px/1.22 'Fig';color:#1f6a96">A lei já foi aprovada. Onde e quanto vai custar, ninguém sabe ainda.</p>
<div style="position:absolute;left:72px;right:72px;top:1260px;height:90px;display:flex;align-items:center;justify-content:space-between;color:#fff;font:500 28px/1 'Fig'">
  <span>Lei 4.451/2026 · aprovada por <b style="font-weight:700">10 a 2</b></span>
  <span style="font-weight:700">Arrasta e vê quem votou →</span>
</div>""",
    b64(MJ / "estacionamento_capa.png", "image/png"),
)


def rosto(slug: str, tam: int, cor: str, nome_px: int = 24) -> str:
    return (f'<figure style="width:{tam + 40}px;text-align:center">'
            f'<img src="{foto(slug)}" style="width:{tam}px;height:{tam}px;border-radius:50%;object-fit:cover;border:6px solid {cor};background:#fff">'
            f'<figcaption style="font:600 {nome_px}px/1.1 \'Fig\';margin-top:8px">{nomes[slug]}</figcaption></figure>')


grade_sim = "".join(rosto(s, 120, "#1f8f3a") for s in sim)
votos = pagina(
    f"""{marca()}
<h2 style="position:absolute;left:72px;top:150px;font-size:84px;width:940px">Quem liberou a cobrança</h2>
<div style="position:absolute;left:72px;top:262px;font:700 30px/1 'Fig';color:#1f8f3a">SIM · 10 vereadores</div>
<div style="position:absolute;left:52px;top:308px;width:976px;display:flex;flex-wrap:wrap;gap:22px 16px">{grade_sim}</div>
<div style="position:absolute;left:72px;top:736px;font:700 30px/1 'Fig';color:#d03b3b">NÃO · 2 vereadores</div>
<div style="position:absolute;left:52px;top:782px;display:flex;gap:18px">{''.join(rosto(s, 150, '#d03b3b', 26) for s in nao)}</div>
<p style="position:absolute;left:72px;top:1010px;width:560px;font:500 26px/1.3 'Fig';color:#3c4654">
  <b style="font-weight:700">Sem voto registrado:</b> {nomes[sem_voto[0]]} e {nomes[sem_voto[1]]}.<br>
  <b style="font-weight:700">{nomes[presidente]}</b> é o presidente da Câmara e não vota.</p>
<p style="position:absolute;left:72px;top:1232px;width:560px;font:500 22px/1.3 'Fig';color:#5b6573">Fonte: resumo oficial da 6ª sessão extraordinária, 17/03/2026 (2ª discussão e redação final do PL 190/2025).</p>""",
    b64(MJ / "estacionamento_votos.png", "image/png"),
)

placa = ("position:absolute;display:flex;align-items:center;justify-content:center;text-align:center;"
         "background:#fff8f0;font:700 30px/1.02 'Bri';font-stretch:82%;letter-spacing:-.02em;color:#1c2430")
falta = pagina(
    f"""{marca()}
<h2 style="position:absolute;left:72px;top:150px;font-size:84px;width:940px">O que a lei deixou <span class="v">em aberto</span></h2>
<ul style="position:absolute;left:72px;top:336px;width:936px;list-style:none;font:500 30px/1.28 'Fig';display:grid;gap:14px">
  <li><b style="font-weight:700">Ruas:</b> quem escolhe é a CMT, depois.</li>
  <li><b style="font-weight:700">Preço:</b> sai por decreto do prefeito.</li>
  <li><b style="font-weight:700">Carro furtado ou batido na vaga:</b> Prefeitura e empresa não pagam, a não ser que se prove culpa da empresa.</li>
</ul>
<div style="{placa};left:748px;top:596px;width:193px;height:111px">Quais<br>ruas?</div>
<div style="{placa};left:654px;top:758px;width:193px;height:112px">Quanto<br>custa?</div>
<div style="{placa};left:561px;top:919px;width:193px;height:108px">Furtou,<br>quem paga?</div>
<p style="position:absolute;left:72px;top:1272px;width:936px;font:700 32px/1.2 'Fig';color:#1f6a96">Tu acha justo pagar pra parar na rua? Comenta aí.</p>""",
    b64(MJ / "estacionamento_falta.png", "image/png"),
)

with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={"width": 1080, "height": 1350})
    for nome, html in (("1_capa", capa), ("2_votos", votos), ("3_o-que-falta", falta)):
        pg.set_content(html)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / f"{nome}.png"))
    nav.close()
print("ok", SAIDA)
