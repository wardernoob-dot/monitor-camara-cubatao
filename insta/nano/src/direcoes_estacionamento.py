"""Tres direcoes de arte (capa + slide de votos) pro post do estacionamento.

Uso: python insta/nano/src/direcoes_estacionamento.py <pasta_com_node_modules_das_fontes> <pasta_saida>
Votos: docs/data/dados.json, votacao id 50 (PL 190/2025, 2a discussao e redacao final, 17/03/2026).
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
SEM = ["batore", "rony-martins"]  # 15 cadeiras na epoca; fora da lista e nao presidente
assert not set(SEM) & set(vot["votos"]) and PRES not in vot["votos"]
FOTO = {s: b64(RAIZ / "docs/fotos" / f"{s}.webp", "image/webp") for s in SIM + NAO + SEM + [PRES]}
FONTE = "Fonte: resumo oficial da 6ª sessão extraordinária, 17/03/2026 (2ª discussão do PL 190/2025)"


def nome(s):
    return VER[s]["exibicao"]


def font(fam, path, extra=""):
    return f"@font-face{{font-family:'{fam}';src:url('{b64(NM / path, 'font/woff2')}') format('woff2');{extra}}}"


FONTES = (font("Fig", "@fontsource-variable/figtree/files/figtree-latin-wght-normal.woff2", "font-weight:300 900")
          + font("Bri", "@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-standard-normal.woff2", "font-weight:200 800;font-stretch:75% 100%")
          + font("Anton", "@fontsource/anton/files/anton-latin-400-normal.woff2")
          + font("Arc", "@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2", "font-weight:100 900;font-stretch:62% 125%"))
BASE = FONTES + """*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1350px;overflow:hidden}
body{position:relative;font-family:'Fig';color:#16202b}.abs{position:absolute}
.rosto{display:flex;align-items:center;gap:18px}.rosto img{border-radius:50%;object-fit:cover;flex:none}
"""
CAPA = b64(MJ / "estacionamento_capa.png", "image/png")
VOTOS = b64(MJ / "estacionamento_votos.png", "image/png")


def pag(css, corpo):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{BASE}{css}</style></head><body>{corpo}</body></html>"


def rosto(s, tam, cor, fs=32, sub=True):
    p = f"<small style='display:block;font:500 26px/1.2 Fig;color:#5b6573'>{VER[s]['partido']}</small>" if sub else ""
    return (f"<div class='rosto'><img src='{FOTO[s]}' style='width:{tam}px;height:{tam}px;border:5px solid {cor}'>"
            f"<div style='font:700 {fs}px/1.1 Fig'>{nome(s)}{p}</div></div>")


# ---------- A: jornal de rua ----------
A_CSS = ".hd{font-family:'Anton';text-transform:uppercase;line-height:.95;letter-spacing:.005em}"
a_capa = pag(A_CSS + "body{background:#f4f1ea}", f"""
<div class="abs hd" style="left:72px;top:56px;font-size:58px">Voto a voto</div>
<div class="abs" style="left:72px;top:128px;width:936px;border-top:6px solid #16202b;border-bottom:2px solid #16202b;height:14px"></div>
<div class="abs" style="left:72px;top:156px;font:600 28px/1 Fig;color:#3c4654">Cubatão · Câmara Municipal · Lei 4.451/2026</div>
<h1 class="abs hd" style="left:72px;top:214px;width:936px;font-size:112px">Pagou a vaga e furtaram o carro?</h1>
<p class="abs hd" style="left:72px;top:458px;width:936px;font-size:76px;color:#d03b3b">Prefeitura e empresa não indenizam.</p>
<div class="abs" style="left:72px;top:620px;width:936px;height:560px;overflow:hidden;border:4px solid #16202b">
  <img src="{CAPA}" style="width:936px;position:absolute;top:-560px"></div>
<p class="abs" style="left:72px;top:1204px;width:936px;font:500 32px/1.25 Fig">Só se ficar provado que a empresa teve culpa. A lei do estacionamento pago passou na Câmara por <b>10 a 2</b>.</p>
<p class="abs" style="right:72px;top:1290px;font:800 30px/1 Fig;color:#d03b3b">arrasta e vê quem votou</p>
""")
a_votos = pag(A_CSS + "body{background:#f4f1ea}", f"""
<div class="abs hd" style="left:72px;top:56px;font-size:58px">Voto a voto</div>
<div class="abs" style="left:72px;top:128px;width:936px;border-top:6px solid #16202b;border-bottom:2px solid #16202b;height:14px"></div>
<h2 class="abs hd" style="left:72px;top:176px;font-size:104px">Quem votou</h2>
<div class="abs" style="left:72px;top:300px;width:470px">
  <div class="hd" style="font-size:52px;color:#1f8f3a;margin-bottom:18px">A favor · 10</div>
  <div style="display:grid;gap:14px">{''.join(rosto(s, 74, '#1f8f3a', 30, False) for s in SIM)}</div></div>
<div class="abs" style="left:46px;top:300px;width:2px;height:0"></div>
<div class="abs" style="left:574px;top:300px;width:434px;border-left:2px solid #16202b;padding-left:30px;height:900px">
  <div class="hd" style="font-size:52px;color:#d03b3b;margin-bottom:18px">Contra · 2</div>
  <div style="display:grid;gap:14px">{''.join(rosto(s, 74, '#d03b3b', 30, False) for s in NAO)}</div>
  <div class="hd" style="font-size:40px;margin:56px 0 16px">Sem voto registrado</div>
  <div style="display:grid;gap:14px">{''.join(rosto(s, 74, '#8a939e', 30, False) for s in SEM)}</div>
  <div class="hd" style="font-size:40px;margin:56px 0 16px">Presidente, não vota</div>
  {rosto(PRES, 74, '#8a939e', 30, False)}</div>
<p class="abs" style="left:72px;top:1262px;width:936px;font:500 26px/1.3 Fig;color:#3c4654">{FONTE}</p>
""")

# ---------- B: a ilustracao manda ----------
B_CSS = "h1,h2{font-family:'Bri';font-weight:700;font-stretch:80%;letter-spacing:-.03em;line-height:.95}"
b_capa = pag(B_CSS, f"""
<img class="abs" src="{CAPA}" style="inset:0;width:1080px;height:1350px">
<h1 class="abs" style="left:72px;top:84px;width:936px;font-size:104px">Tu vai pagar<br>pra parar na rua.</h1>
<p class="abs" style="left:72px;top:318px;width:700px;font:500 38px/1.25 Fig;color:#1f6a96">Onde e quanto, a lei não diz. E se furtarem teu carro na vaga, ninguém indeniza.</p>
<p class="abs" style="left:72px;top:1279px;font:600 30px/1 Fig;color:#fff">Lei 4.451/2026 · Câmara aprovou por 10 a 2</p>
<p class="abs" style="right:72px;top:1279px;font:800 30px/1 Fig;color:#fff">arrasta</p>
""")
b_votos = pag(B_CSS, f"""
<img class="abs" src="{VOTOS}" style="inset:0;width:1080px;height:1350px">
<h2 class="abs" style="left:72px;top:84px;width:936px;font-size:92px">Quem votou a favor</h2>
<div class="abs" style="left:72px;top:212px;width:936px;display:flex;flex-wrap:wrap;gap:26px 0">
  {''.join(f"<figure style='width:187px;text-align:center'><img src='{FOTO[s]}' style='width:128px;height:128px;border-radius:50%;object-fit:cover;border:6px solid #1f8f3a'><figcaption style='font:700 28px/1.1 Fig;margin-top:8px'>{nome(s)}</figcaption></figure>" for s in SIM)}</div>
<h2 class="abs" style="left:72px;top:712px;font-size:64px;color:#d03b3b">Contra</h2>
<div class="abs" style="left:72px;top:792px;display:grid;gap:16px">{''.join(rosto(s, 110, '#d03b3b', 32) for s in NAO)}</div>
<p class="abs" style="left:72px;top:1060px;width:520px;font:500 30px/1.3 Fig">Sem voto registrado: {nome(SEM[0])} e {nome(SEM[1])}. {nome(PRES)} é o presidente e não vota.</p>
<p class="abs" style="left:72px;top:1240px;width:520px;font:500 24px/1.3 Fig;color:#5b6573">{FONTE}</p>
""")

# ---------- C: o placar ----------
C_CSS = ".n{font-family:'Arc';font-weight:800;font-stretch:62%;letter-spacing:-.04em;line-height:.8}"
c_capa = pag(C_CSS + "body{background:#fbf1e5}", f"""
<div class="abs" style="left:0;top:560px;width:1080px;height:790px;overflow:hidden"><img src="{CAPA}" style="width:1080px;position:absolute;top:-560px"></div>
<div class="abs n" style="left:60px;top:70px;font-size:430px"><span style="color:#1f8f3a">10</span><span style="font-size:200px;color:#16202b;padding:0 14px">a</span><span style="color:#d03b3b">2</span></div>
<p class="abs" style="left:72px;top:440px;width:936px;font:700 50px/1.12 Fig">foi o placar pra tu pagar pra estacionar na rua em Cubatão.</p>
<p class="abs" style="left:72px;top:1279px;font:600 30px/1 Fig;color:#fff">Lei 4.451/2026 · onde e quanto, ainda ninguém sabe</p>
<p class="abs" style="right:72px;top:1279px;font:800 30px/1 Fig;color:#fff">arrasta</p>
""")
c_votos = pag(C_CSS + "body{background:#fbf1e5}", f"""
<div class="abs n" style="left:56px;top:60px;font-size:330px;color:#1f8f3a">10</div>
<p class="abs" style="left:330px;top:120px;width:680px;font:800 48px/1.05 Fig">votaram a favor</p>
<div class="abs" style="left:330px;top:186px;width:690px;display:grid;grid-template-columns:1fr 1fr;gap:14px 20px">{''.join(rosto(s, 66, '#1f8f3a', 28, False) for s in SIM)}</div>
<div class="abs" style="left:72px;top:640px;width:936px;border-top:3px solid #16202b"></div>
<div class="abs n" style="left:56px;top:680px;font-size:330px;color:#d03b3b">2</div>
<p class="abs" style="left:330px;top:740px;font:800 48px/1.05 Fig">votaram contra</p>
<div class="abs" style="left:330px;top:806px;display:grid;gap:16px">{''.join(rosto(s, 66, '#d03b3b', 28, False) for s in NAO)}</div>
<div class="abs" style="left:72px;top:1004px;width:936px;border-top:3px solid #16202b"></div>
<p class="abs" style="left:72px;top:1036px;width:936px;font:500 32px/1.3 Fig">Sem voto registrado: {nome(SEM[0])} e {nome(SEM[1])}.<br>{nome(PRES)} é o presidente da Câmara e não vota.</p>
<p class="abs" style="left:72px;top:1250px;width:936px;font:500 24px/1.3 Fig;color:#5b6573">{FONTE}</p>
""")

with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={"width": 1080, "height": 1350})
    for nome_arq, html in (("A1", a_capa), ("A2", a_votos), ("B1", b_capa), ("B2", b_votos), ("C1", c_capa), ("C2", c_votos)):
        pg.set_content(html)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / f"{nome_arq}.png"))
    nav.close()
print("ok")
