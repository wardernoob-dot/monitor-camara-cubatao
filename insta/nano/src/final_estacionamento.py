"""Carrossel final do estacionamento (4:5): capa, votos, o que a lei diz.

Uso: python insta/nano/src/final_estacionamento.py <pasta_com_node_modules_das_fontes> <pasta_saida>
Votos: docs/data/dados.json, votacao id 50 (PL 190/2025, 2a discussao e redacao final, 17/03/2026).
Fatos da lei: reportagens/estacionamento-rotativo.md.
Regras aplicadas: huashu-design (texto >= 36 px, rotulo >= 28 px no 1080), banner-design (2 familias,
1 chamada, area segura), hallmark (tokens no :root, sem string com ponto do meio, sem rotulo em caixa alta).
"""
import base64
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[3]
NM = pathlib.Path(sys.argv[1]) / "node_modules"
SAIDA = pathlib.Path(sys.argv[2])
SAIDA.mkdir(parents=True, exist_ok=True)
MJ = RAIZ / "insta/nano/mj"


def b64(p, mime):
    return f"data:{mime};base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()


dados = json.loads((RAIZ / "docs/data/dados.json").read_text())
vot = next(v for v in dados["votacoes"] if v["id"] == 50)
assert vot["materia"] == "pl-190-2025" and (vot["sim"], vot["nao"]) == (10, 2)
VER = {v["slug"]: v for v in dados["vereadores"]}
PRES = next(s for s, v in VER.items() if v.get("cargo") == "presidente")
SIM = sorted((s for s, x in vot["votos"].items() if x == "SIM"), key=lambda s: VER[s]["exibicao"])
NAO = sorted((s for s, x in vot["votos"].items() if x == "NAO"), key=lambda s: VER[s]["exibicao"])
SEM = ["batore", "rony-martins"]  # 15 cadeiras na epoca: fora da lista e nao presidente
assert not set(SEM) & set(vot["votos"]) and PRES not in vot["votos"]
FOTO = {s: b64(RAIZ / "docs/fotos" / f"{s}.webp", "image/webp") for s in SIM + NAO + SEM + [PRES]}


def nome(s):
    return VER[s]["exibicao"]


def font(fam, path, extra):
    return f"@font-face{{font-family:'{fam}';src:url('{b64(NM / path, 'font/woff2')}') format('woff2');{extra}}}"


CSS = (font("Display", "@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-standard-normal.woff2", "font-weight:200 800;font-stretch:75% 100%")
       + font("Texto", "@fontsource-variable/figtree/files/figtree-latin-wght-normal.woff2", "font-weight:300 900")
       + """
:root{--tinta:#16202b;--cinza:#4a5562;--fundo:#fbf1e5;--vermelho:#c8322f;--verde:#1d7f35;--azul:#1f6a96;--branco:#ffffff;
--display:'Display';--texto:'Texto';--m:88px}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1350px;overflow-x:clip}
body{position:relative;font-family:var(--texto);color:var(--tinta);background:var(--fundo);overflow:hidden}
.abs{position:absolute}.arte{position:absolute;inset:0;width:1080px;height:1350px}
.titulo{font-family:var(--display);font-weight:760;font-stretch:80%;letter-spacing:-.03em;line-height:.94;color:var(--tinta)}
.texto{font:500 38px/1.25 var(--texto)}
.rotulo{font:600 28px/1.25 var(--texto);color:var(--cinza)}
.rosto{display:flex;align-items:center;gap:18px;font:700 30px/1.1 var(--texto)}
.rosto img{width:84px;height:84px;border-radius:50%;object-fit:cover;flex:none;border:5px solid var(--cor)}
.placar{font-family:var(--display);font-weight:800;font-stretch:75%;letter-spacing:-.05em;line-height:.78}
""")


def pag(corpo):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{corpo}</body></html>"


def rosto(s, cor):
    return f"<div class='rosto' style='--cor:var({cor})'><img src='{FOTO[s]}' alt=''><span>{nome(s)}</span></div>"


capa = pag(f"""
<img class="arte" src="{b64(MJ / 'estacionamento_capa.png', 'image/png')}" alt="">
<h1 class="abs titulo" style="left:var(--m);top:92px;width:904px;font-size:112px">Furtaram teu carro na vaga paga?</h1>
<p class="abs texto" style="left:var(--m);top:350px;width:760px;color:var(--azul)">A lei diz que Prefeitura e empresa não indenizam, a não ser que a culpa seja da empresa.</p>
<p class="abs" style="left:var(--m);top:1280px;font:600 30px/1 var(--texto);color:var(--branco)">Lei 4.451/2026, aprovada por 10 a 2</p>
<p class="abs" style="right:var(--m);top:1280px;font:800 30px/1 var(--texto);color:var(--branco)">Arrasta pro lado</p>
""")

votos = pag(f"""
<h2 class="abs titulo" style="left:var(--m);top:84px;font-size:84px">Quem aprovou a cobrança</h2>
<div class="abs placar" style="left:72px;top:206px;font-size:300px;color:var(--verde)">10</div>
<p class="abs" style="left:var(--m);top:448px;font:800 34px/1 var(--texto);color:var(--verde)">a favor</p>
<div class="abs" style="left:372px;top:214px;width:620px;display:grid;grid-template-columns:1fr 1fr;gap:16px 24px">{''.join(rosto(s, '--verde') for s in SIM)}</div>
<div class="abs" style="left:var(--m);top:780px;width:904px;border-top:3px solid var(--tinta)"></div>
<div class="abs placar" style="left:86px;top:824px;font-size:300px;color:var(--vermelho)">2</div>
<p class="abs" style="left:var(--m);top:1066px;font:800 34px/1 var(--texto);color:var(--vermelho)">contra</p>
<div class="abs" style="left:372px;top:840px;display:grid;gap:16px">{''.join(rosto(s, '--vermelho') for s in NAO)}</div>
<p class="abs texto" style="left:372px;top:1046px;width:620px;font-size:30px;color:var(--cinza)">Sem voto registrado: {nome(SEM[0])} e {nome(SEM[1])}. {nome(PRES)} é o presidente e não vota.</p>
<p class="abs rotulo" style="left:var(--m);top:1216px;width:904px">Fonte: resumo oficial da 6ª sessão extraordinária, 17/03/2026, 2ª discussão do PL 190/2025</p>
""")

placa = ("position:absolute;display:flex;align-items:center;justify-content:center;text-align:center;background:#fff8f0;"
         "font:760 32px/1 var(--display);font-stretch:80%;color:var(--tinta)")
lei = pag(f"""
<img class="arte" src="{b64(MJ / 'estacionamento_falta.png', 'image/png')}" alt="">
<h2 class="abs titulo" style="left:var(--m);top:84px;width:904px;font-size:84px">O que a lei já decidiu</h2>
<p class="abs texto" style="left:var(--m);top:196px;width:904px">Se teu carro for furtado, roubado, batido ou danificado na vaga, <b style="color:var(--vermelho)">ninguém indeniza</b>. Só se ficar provado que a empresa teve culpa.</p>
<p class="abs texto" style="left:var(--m);top:398px;width:904px">A cobrança começa em janeiro de 2027.</p>
<p class="abs" style="left:620px;top:500px;width:372px;font:800 34px/1.15 var(--texto);color:var(--azul)">E o que ainda ninguém sabe:</p>
<div style="{placa};left:748px;top:596px;width:193px;height:111px">Quais<br>ruas?</div>
<div style="{placa};left:654px;top:758px;width:193px;height:112px">Quanto<br>custa?</div>
<div style="{placa};left:561px;top:919px;width:193px;height:108px">Qual<br>empresa?</div>
<p class="abs" style="left:var(--m);top:1268px;width:904px;font:700 34px/1.2 var(--texto);color:var(--azul)">É justo pagar pra parar em rua pública? Comenta.</p>
""")

with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={"width": 1080, "height": 1350})
    for arq, html in (("1_capa", capa), ("2_votos", votos), ("3_o-que-a-lei-diz", lei)):
        pg.set_content(html)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / f"{arq}.png"))
    nav.close()
print("ok")
