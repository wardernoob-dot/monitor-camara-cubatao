import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = ROOT / "insta" / "nano" / "src"
HTML_DIR = SRC_DIR / "html"
ASSETS_DIR = SRC_DIR / "assets"
FOTOS_DIR = ROOT / "docs" / "fotos"
DADOS_PATH = ROOT / "docs" / "data" / "dados.json"

OUT_V1 = ROOT / "insta" / "nano" / "previas" / "2026-12-10_estacionamento_v1"
OUT_V2 = ROOT / "insta" / "nano" / "previas" / "2026-12-10_estacionamento_v2"

EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

LOGO_SVG = """<svg viewBox="0 0 48 48" width="44" height="44" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="46" height="46" rx="12" fill="#fdecea" stroke="#f3b9b0" stroke-width="2"/>
  <g transform="translate(1.5 0.5) scale(0.94)" fill="none" stroke-linecap="round">
    <path d="M12 31l-8 5" stroke="#ee4b36" stroke-width="2.6"/>
    <ellipse cx="22" cy="29" rx="12" ry="7.4" transform="rotate(-10 22 29)" fill="#ee4b36"/>
    <path d="M29 24c7-1 8-9 5-13" stroke="#ee4b36" stroke-width="3.8"/>
    <circle cx="34.4" cy="9.6" r="2.9" fill="#ee4b36"/>
    <path d="M36.4 10.6c4.6.2 7.2 3 8.2 8" stroke="#2b2b30" stroke-width="2"/>
    <path d="M20 36l-1 9M25 36.4l1 8.6" stroke="#2b2b30" stroke-width="1.8"/>
    <path d="M13 26c3 1 6 1 8-1" stroke="#26262b" stroke-width="1.6" opacity=".55"/>
  </g>
</svg>"""

SERRA_BG_SVG = """<svg class="serra-watermark" viewBox="0 0 1080 340" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M0 240 L120 175 L230 205 L380 115 L510 165 L660 85 L810 155 L940 120 L1080 170 L1080 340 L0 340 Z" fill="#1f6a96" fill-opacity="0.065"/>
  <path d="M0 270 L160 210 L310 245 L470 170 L620 225 L790 160 L960 215 L1080 190 L1080 340 L0 340 Z" fill="#1f8f3a" fill-opacity="0.055"/>
</svg>"""

FONT_HEAD = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet">"""


def file_uri(path: Path) -> str:
    return path.resolve().as_uri()


def load_vote_50():
    with open(DADOS_PATH, "r", encoding="utf-8") as f:
        dados = json.load(f)

    v50 = next(v for v in dados["votacoes"] if v["id"] == 50)
    assert v50["materia"] == "pl-190-2025"
    assert v50["sim"] == 10 and v50["nao"] == 2
    assert v50["data"] == "2026-03-17"

    ver_by_slug = {v["slug"]: v for v in dados["vereadores"]}

    contra = []
    afavor = []
    for slug, voto in v50["votos"].items():
        v = ver_by_slug[slug]
        item = {
            "slug": slug,
            "nome": v["exibicao"],
            "partido": v["partido"],
            "iniciais": v["iniciais"],
            "foto": file_uri(ROOT / "docs" / v["foto"]) if (ROOT / "docs" / v["foto"]).exists() else None,
        }
        if voto == "NAO":
            contra.append(item)
        elif voto == "SIM":
            afavor.append(item)

    contra.sort(key=lambda x: x["nome"])
    afavor.sort(key=lambda x: x["nome"])

    # Na sessão de 17/03/2026, Carioca era titular; os outros dois sem voto registrado eram Batoré e Rony Martins,
    # e Topete presidiu a sessão (não vota). Confere com dados.json e post oficial.
    sem_voto_slugs = ["batore", "rony-martins"]
    sem_voto = []
    for slug in sem_voto_slugs:
        v = ver_by_slug[slug]
        sem_voto.append({
            "slug": slug,
            "nome": v["exibicao"],
            "partido": v["partido"],
            "iniciais": v["iniciais"],
            "foto": file_uri(ROOT / "docs" / v["foto"]) if (ROOT / "docs" / v["foto"]).exists() else None,
        })

    pres_v = ver_by_slug["topete"]
    presidente = {
        "slug": "topete",
        "nome": pres_v["exibicao"],
        "partido": pres_v["partido"],
        "iniciais": pres_v["iniciais"],
        "foto": file_uri(ROOT / "docs" / pres_v["foto"]) if (ROOT / "docs" / pres_v["foto"]).exists() else None,
    }

    assert len(contra) == 2
    assert len(afavor) == 10
    assert len(sem_voto) == 2
    return {
        "v50": v50,
        "contra": contra,
        "afavor": afavor,
        "sem_voto": sem_voto,
        "presidente": presidente,
        "prefeito_foto": file_uri(FOTOS_DIR / "executivo" / "prefeito.webp"),
    }


def person_html(p, ring_cls, badge_char, badge_cls, size_cls="av-md", muted=False):
    img_cls = "av-img muted" if muted else "av-img"
    if p["foto"]:
        inner = f'<img class="{img_cls}" src="{p["foto"]}" alt="{p["nome"]}">'
    else:
        inner = f'<div class="av-fallback">{p["iniciais"]}</div>'
    return f"""
    <div class="person {size_cls}">
      <div class="av-wrap {ring_cls}">
        {inner}
        <span class="av-badge {badge_cls}">{badge_char}</span>
      </div>
      <div class="p-name">{p["nome"]}</div>
    </div>"""


COMMON_BASE_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1080px;
    height: 1350px;
    overflow: hidden;
    font-family: 'Inter', 'Segoe UI', Arial, sans-serif;
    color: #13222e;
    -webkit-font-smoothing: antialiased;
  }
  .slide {
    position: relative;
    width: 1080px;
    height: 1350px;
    overflow: hidden;
    background: #fbeadf;
  }
  .brand-row {
    display: flex;
    align-items: center;
    gap: 18px;
    /* Mantem canto superior direito livre pro contador 1/3 do Instagram */
    max-width: 820px;
  }
  .brand-mark {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .brand-text {
    display: flex;
    flex-direction: column;
    line-height: 1.05;
  }
  .brand-title {
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 27px;
    color: #13222e;
    letter-spacing: -0.02em;
  }
  .brand-sub {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.1em;
    color: #556673;
    text-transform: uppercase;
    margin-top: 2px;
  }
  .kicker-pill {
    display: inline-flex;
    align-items: center;
    padding: 9px 20px;
    border-radius: 999px;
    background: #d03b3b;
    color: #ffffff;
    font-size: 19px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    box-shadow: 0 4px 12px rgba(208, 59, 59, 0.25);
  }
  .kicker-pill.blue {
    background: #154e70;
    box-shadow: 0 4px 12px rgba(21, 78, 112, 0.22);
  }
  .serra-watermark {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 130px;
    width: 1080px;
    height: 300px;
    pointer-events: none;
    z-index: 0;
  }
"""


# ==============================================================================
# VERSION 1
# ==============================================================================

def build_v1_capa(data):
    art_uri = file_uri(ASSETS_DIR / "v1_capa_art.jpg")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{FONT_HEAD}
<style>
{COMMON_BASE_CSS}
  .slide {{
    background: linear-gradient(180deg, #fae2cb 0%, #f8d4b5 36%, #f3b78f 55%, #154e70 100%);
  }}
  .art-layer {{
    position: absolute;
    left: 0;
    top: 112px;
    width: 1080px;
    height: 1055px;
    overflow: hidden;
    -webkit-mask-image: linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.35) 5%, #000 16%, #000 96%, transparent 100%);
    mask-image: linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.35) 5%, #000 16%, #000 96%, transparent 100%);
  }}
  .art-layer img {{
    width: 1080px;
    height: 1440px;
    object-fit: cover;
    object-position: center top;
    transform: translateY(-338px);
  }}
  .header-zone {{
    position: relative;
    z-index: 3;
    padding: 40px 56px 0 56px;
  }}
  h1 {{
    margin-top: 20px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 72px;
    line-height: 1.02;
    letter-spacing: -0.035em;
    color: #10212e;
    max-width: 960px;
  }}
  h1 .hl {{
    color: #d03b3b;
  }}
  .sub-question {{
    margin-top: 16px;
    font-size: 33px;
    font-weight: 700;
    line-height: 1.2;
    color: #154e70;
    max-width: 968px;
  }}
  .footer-bar {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 4;
    background: linear-gradient(180deg, #175478 0%, #103c58 100%);
    padding: 20px 56px 26px 56px;
    border-top: 5px solid #e8a21a;
  }}
  .facts-strip {{
    display: grid;
    grid-template-columns: 1.12fr 0.88fr 1.15fr;
    gap: 24px;
    padding-bottom: 16px;
    border-bottom: 1px solid rgba(255,255,255,0.2);
  }}
  .fact-item {{
    position: relative;
  }}
  .fact-item + .fact-item {{
    padding-left: 24px;
    border-left: 1px solid rgba(255,255,255,0.22);
  }}
  .fact-label {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #9ad0ee;
    margin-bottom: 4px;
  }}
  .fact-val {{
    font-size: 31px;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.15;
    letter-spacing: -0.015em;
  }}
  .fact-val.warn {{
    color: #ffd36e;
  }}
  .cta-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 20px;
  }}
  .cta-btn {{
    display: inline-flex;
    align-items: center;
    gap: 16px;
    background: #ffffff;
    color: #10212e;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 32px;
    font-weight: 800;
    padding: 13px 20px 13px 30px;
    border-radius: 999px;
    letter-spacing: -0.015em;
  }}
  .cta-arrow {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    border-radius: 50%;
    background: #d03b3b;
    color: #ffffff;
    font-size: 28px;
    line-height: 1;
  }}
  .law-meta {{
    text-align: right;
    color: #d6eaf6;
  }}
  .law-num {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 32px;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.1;
  }}
  .law-sub {{
    font-size: 20px;
    font-weight: 600;
    color: #a9d5ee;
    margin-top: 3px;
  }}
</style>
</head>
<body>
  <div class="slide">
    <div class="art-layer">
      <img src="{art_uri}" alt="Guará diante do parquímetro em Cubatão">
    </div>

    <div class="header-zone">
      <div class="brand-row">
        <div class="brand-mark">
          {LOGO_SVG}
          <div class="brand-text">
            <span class="brand-title">Voto a voto</span>
            <span class="brand-sub">Câmara de Cubatão</span>
          </div>
        </div>
        <span class="kicker-pill">Mexe no bolso</span>
      </div>

      <h1>Estacionar na rua vai ser <span class="hl">pago</span> em Cubatão.</h1>
      <div class="sub-question">Sem dizer onde nem quanto. Teu vereador aprovou?</div>
    </div>

    <div class="footer-bar">
      <div class="facts-strip">
        <div class="fact-item">
          <div class="fact-label">Quem propôs</div>
          <div class="fact-val">Prefeito César</div>
        </div>
        <div class="fact-item">
          <div class="fact-label">Começa em</div>
          <div class="fact-val">Jan / 2027</div>
        </div>
        <div class="fact-item">
          <div class="fact-label">Ruas e preço</div>
          <div class="fact-val warn">Ainda indefinidos</div>
        </div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">
          <span>Arrasta e vê quem votou</span>
          <span class="cta-arrow">→</span>
        </div>
        <div class="law-meta">
          <div class="law-num">Lei 4.451/2026</div>
          <div class="law-sub">Diário Oficial · 27/03/2026</div>
        </div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_v1_votos(data):
    contra_html = "".join(
        person_html(p, "ring-nao", "✕", "badge-nao", "av-lg")
        for p in data["contra"]
    )
    sem_voto_html = "".join(
        person_html(p, "ring-sem", "–", "badge-sem", "av-sm", muted=True)
        for p in data["sem_voto"]
    )
    pres_html = person_html(data["presidente"], "ring-pres", "★", "badge-pres", "av-sm")
    afavor_html = "".join(
        person_html(p, "ring-sim", "✓", "badge-sim", "av-md")
        for p in data["afavor"]
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{FONT_HEAD}
<style>
{COMMON_BASE_CSS}
  .slide {{
    background: linear-gradient(180deg, #fdf3ea 0%, #fbe8d8 68%, #f6d5bc 100%);
  }}
  .content {{
    position: relative;
    z-index: 2;
    padding: 42px 54px 0 54px;
  }}
  h1 {{
    margin-top: 20px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 66px;
    line-height: 1.02;
    letter-spacing: -0.035em;
    color: #10212e;
  }}
  .vote-lead {{
    margin-top: 10px;
    font-size: 29px;
    font-weight: 600;
    color: #3e5261;
    white-space: nowrap;
  }}
  .vote-lead strong {{
    color: #10212e;
    font-weight: 800;
  }}
  .score-bar {{
    margin-top: 18px;
    display: flex;
    height: 14px;
    border-radius: 999px;
    overflow: hidden;
    gap: 5px;
  }}
  .score-nao {{
    width: 17%;
    background: #d03b3b;
    border-radius: 999px 0 0 999px;
  }}
  .score-sim {{
    width: 83%;
    background: #1f8f3a;
    border-radius: 0 999px 999px 0;
  }}

  .top-groups {{
    margin-top: 26px;
    display: grid;
    grid-template-columns: 1.05fr 0.92fr 0.48fr;
    gap: 24px;
    align-items: start;
    padding-bottom: 24px;
    border-bottom: 2px solid rgba(21, 78, 112, 0.14);
  }}
  .group-col.sep {{
    padding-left: 24px;
    border-left: 2px solid rgba(21, 78, 112, 0.14);
  }}
  .sec-head {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 16px;
  }}
  .tag {{
    display: inline-flex;
    align-items: center;
    padding: 6px 16px;
    border-radius: 999px;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #fff;
  }}
  .tag.nao {{ background: #d03b3b; }}
  .tag.sim {{ background: #1f8f3a; }}
  .tag.sem {{ background: #647482; }}
  .tag.pres {{ background: #154e70; }}
  .sec-count {{
    font-size: 26px;
    font-weight: 700;
    color: #2f4352;
  }}
  .sec-note {{
    font-size: 19px;
    font-weight: 700;
    color: #526573;
    margin-top: 4px;
  }}

  .row-flex {{
    display: flex;
    gap: 26px;
    align-items: flex-start;
  }}
  .row-flex.tight {{
    gap: 18px;
  }}

  .sim-section {{
    margin-top: 22px;
  }}
  .sim-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 22px 14px;
  }}

  .person {{
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
  }}
  .av-wrap {{
    position: relative;
    border-radius: 50%;
    padding: 4px;
  }}
  .av-lg .av-wrap {{ width: 152px; height: 152px; padding: 5px; }}
  .av-md .av-wrap {{ width: 126px; height: 126px; padding: 5px; }}
  .av-sm .av-wrap {{ width: 122px; height: 122px; padding: 4px; }}

  .ring-nao {{ background: #d03b3b; }}
  .ring-sim {{ background: #1f8f3a; }}
  .ring-sem {{ background: #8c9aa6; }}
  .ring-pres {{ background: #154e70; }}

  .av-img {{
    width: 100%;
    height: 100%;
    border-radius: 50%;
    object-fit: cover;
    object-position: center 18%;
    display: block;
    background: #e0eef5;
    border: 3px solid #fdf3ea;
  }}
  .av-img.muted {{
    filter: grayscale(100%) contrast(0.95) brightness(1.04);
  }}
  .av-fallback {{
    width: 100%;
    height: 100%;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #1f6a96;
    color: #fff;
    font-size: 38px;
    font-weight: 800;
  }}
  .av-badge {{
    position: absolute;
    right: -2px;
    bottom: -2px;
    width: 40px;
    height: 40px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-size: 22px;
    font-weight: 900;
    border: 3px solid #fdf3ea;
  }}
  .av-md .av-badge, .av-sm .av-badge {{
    width: 34px;
    height: 34px;
    font-size: 19px;
  }}
  .badge-nao {{ background: #d03b3b; }}
  .badge-sim {{ background: #1f8f3a; }}
  .badge-sem {{ background: #647482; }}
  .badge-pres {{ background: #154e70; color: #ffd36e; }}

  .p-name {{
    margin-top: 9px;
    font-size: 26px;
    font-weight: 800;
    line-height: 1.12;
    color: #13222e;
    letter-spacing: -0.015em;
  }}
  .av-lg .p-name {{
    font-size: 29px;
  }}
  .av-sm .p-name {{
    font-size: 24px;
  }}

  .footer-bar {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 3;
    background: linear-gradient(180deg, #175478 0%, #103c58 100%);
    padding: 22px 54px 26px 54px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-top: 4px solid #1f6a96;
  }}
  .f-col {{
    display: flex;
    flex-direction: column;
    gap: 3px;
  }}
  .f-label {{
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #9ad0ee;
  }}
  .f-val {{
    font-size: 27px;
    font-weight: 800;
    color: #ffffff;
  }}
  .f-next {{
    display: inline-flex;
    align-items: center;
    gap: 12px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 27px;
    font-weight: 800;
    color: #ffd36e;
  }}
</style>
</head>
<body>
  <div class="slide">
    {SERRA_BG_SVG}
    <div class="content">
      <div class="brand-row">
        <div class="brand-mark">
          {LOGO_SVG}
          <div class="brand-text">
            <span class="brand-title">Voto a voto</span>
            <span class="brand-sub">Câmara de Cubatão</span>
          </div>
        </div>
        <span class="kicker-pill blue">Lei 4.451/2026</span>
      </div>

      <h1>Como cada um votou</h1>
      <div class="vote-lead">2ª discussão e redação final · 17/03/2026 · <strong>Aprovado por 10 a 2</strong></div>

      <div class="score-bar">
        <div class="score-nao"></div>
        <div class="score-sim"></div>
      </div>

      <div class="top-groups">
        <div class="group-col">
          <div class="sec-head">
            <span class="tag nao">Contra</span>
            <span class="sec-count">2 votaram não</span>
          </div>
          <div class="row-flex">
            {contra_html}
          </div>
        </div>

        <div class="group-col sep">
          <div class="sec-head">
            <span class="tag sem">Sem voto registrado</span>
          </div>
          <div class="row-flex tight">
            {sem_voto_html}
          </div>
        </div>

        <div class="group-col sep" style="display:flex; flex-direction:column; align-items:center;">
          <div class="sec-head" style="justify-content:center;">
            <span class="tag pres">Presidente</span>
          </div>
          <div class="row-flex tight" style="justify-content:center;">
            {pres_html}
          </div>
          <div class="sec-note" style="text-align:center;">não vota</div>
        </div>
      </div>

      <div class="sim-section">
        <div class="sec-head">
          <span class="tag sim">A favor</span>
          <span class="sec-count">10 aprovaram o estacionamento pago</span>
        </div>
        <div class="sim-grid">
          {afavor_html}
        </div>
      </div>
    </div>

    <div class="footer-bar">
      <div class="f-col">
        <span class="f-label">Fonte dos votos</span>
        <span class="f-val">Resumo oficial da sessão · 17/03/2026</span>
      </div>
      <div class="f-next">Arrasta: o que falta definir →</div>
    </div>
  </div>
</body>
</html>"""


def build_v1_slide3(data):
    art_uri = file_uri(ASSETS_DIR / "v1_slide3_art.jpg")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{FONT_HEAD}
<style>
{COMMON_BASE_CSS}
  .slide {{
    background: linear-gradient(180deg, #fef0e4 0%, #fcece0 58%, #f7dac2 100%);
  }}
  .content {{
    position: relative;
    z-index: 2;
    padding: 44px 56px 0 56px;
  }}
  h1 {{
    margin-top: 22px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 68px;
    line-height: 1.03;
    letter-spacing: -0.035em;
    color: #10212e;
  }}
  h1 .hl {{ color: #d03b3b; }}
  .lead {{
    margin-top: 14px;
    font-size: 33px;
    font-weight: 600;
    line-height: 1.28;
    color: #354b5c;
  }}
  .art-band {{
    margin: 22px -24px 18px -24px;
    height: 410px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }}
  .art-band img {{
    width: 820px;
    height: 460px;
    object-fit: cover;
    mix-blend-mode: multiply;
    -webkit-mask-image: radial-gradient(ellipse 76% 74% at 50% 50%, #000 62%, transparent 98%);
    mask-image: radial-gradient(ellipse 76% 74% at 50% 50%, #000 62%, transparent 98%);
  }}
  .points {{
    display: flex;
    flex-direction: column;
    gap: 28px;
    margin-top: 10px;
  }}
  .pt {{
    padding-left: 26px;
    border-left: 7px solid #d03b3b;
  }}
  .pt.blue {{ border-left-color: #1f6a96; }}
  .pt.amber {{ border-left-color: #e8a21a; }}
  .pt-title {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 37px;
    font-weight: 800;
    color: #10212e;
    line-height: 1.14;
  }}
  .pt-desc {{
    margin-top: 6px;
    font-size: 33px;
    font-weight: 500;
    color: #2c404f;
    line-height: 1.26;
  }}
  .pt-desc strong {{
    color: #10212e;
    font-weight: 800;
  }}

  .footer-bar {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 3;
    background: linear-gradient(180deg, #175478 0%, #103c58 100%);
    padding: 24px 56px 28px 56px;
    border-top: 5px solid #e8a21a;
  }}
  .f-question {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 33px;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.2;
  }}
  .f-question span {{ color: #ffd36e; }}
  .f-meta {{
    margin-top: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 24px;
    font-weight: 600;
    color: #b4dcf2;
  }}
  .f-site {{
    font-weight: 800;
    color: #ffffff;
  }}
</style>
</head>
<body>
  <div class="slide">
    <div class="content">
      <div class="brand-row">
        <div class="brand-mark">
          {LOGO_SVG}
          <div class="brand-text">
            <span class="brand-title">Voto a voto</span>
            <span class="brand-sub">Câmara de Cubatão</span>
          </div>
        </div>
        <span class="kicker-pill">E agora?</span>
      </div>

      <h1>Vai pagar. Mas <span class="hl">sem resposta.</span></h1>
      <div class="lead">A lei entra em vigor em 1º de janeiro de 2027, mas deixou o principal em aberto:</div>

      <div class="art-band">
        <img src="{art_uri}" alt="Guará preocupado ao lado do carro na vaga paga">
      </div>

      <div class="points">
        <div class="pt blue">
          <div class="pt-title">Quais ruas vão cobrar?</div>
          <div class="pt-desc">A lei não diz. A <strong>CMT</strong> ainda vai escolher as ruas e os horários.</div>
        </div>
        <div class="pt">
          <div class="pt-title">Quanto vai custar a hora?</div>
          <div class="pt-desc">Sem valor na lei. O <strong>prefeito</strong> vai fixar o preço por decreto.</div>
        </div>
        <div class="pt amber">
          <div class="pt-title">E se furtarem ou baterem teu carro?</div>
          <div class="pt-desc"><strong>Prefeitura e empresa não indenizam</strong> — só se provar culpa direta da empresa.</div>
        </div>
      </div>
    </div>

    <div class="footer-bar">
      <div class="f-question">E aí, cubatense: <span>vale pagar pra parar na rua?</span> Comenta aqui.</div>
      <div class="f-meta">
        <span>Lei 4.451/2026 · Isento até 15 min em farmácias</span>
        <span class="f-site">votoavoto.surge.sh</span>
      </div>
    </div>
  </div>
</body>
</html>"""


# ==============================================================================
# VERSION 2
# ==============================================================================

def build_v2_capa(data):
    art_uri = file_uri(ASSETS_DIR / "v2_capa_art.jpg")
    prefeito_uri = data["prefeito_foto"]
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{FONT_HEAD}
<style>
{COMMON_BASE_CSS}
  .slide {{
    background: linear-gradient(180deg, #fae2cb 0%, #f8d4b5 36%, #f3b78f 54%, #103c58 100%);
  }}
  .art-layer {{
    position: absolute;
    left: 0;
    top: 120px;
    width: 1080px;
    height: 1050px;
    overflow: hidden;
    -webkit-mask-image: linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.45) 6%, #000 18%, #000 94%, transparent 100%);
    mask-image: linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.45) 6%, #000 18%, #000 94%, transparent 100%);
  }}
  .art-layer img {{
    width: 1080px;
    height: 1440px;
    object-fit: cover;
    object-position: center top;
    transform: translateY(-235px);
  }}
  .header-zone {{
    position: relative;
    z-index: 3;
    padding: 44px 56px 0 56px;
  }}
  h1 {{
    margin-top: 22px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 74px;
    line-height: 1.02;
    letter-spacing: -0.035em;
    color: #10212e;
    max-width: 960px;
  }}
  h1 .hl-box {{
    color: #d03b3b;
  }}
  .sub-question {{
    margin-top: 18px;
    font-size: 35px;
    font-weight: 700;
    line-height: 1.24;
    color: #154e70;
    max-width: 870px;
  }}

  .footer-bar {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 4;
    background: linear-gradient(180deg, rgba(16, 60, 88, 0.97) 0%, #0d324a 100%);
    padding: 24px 56px 30px 56px;
    border-top: 5px solid #d03b3b;
  }}
  .meta-line {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    padding-bottom: 18px;
    border-bottom: 1px solid rgba(255,255,255,0.18);
  }}
  .proposer {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .proposer img {{
    width: 60px;
    height: 60px;
    border-radius: 50%;
    object-fit: cover;
    object-position: center 20%;
    border: 3px solid #9ad0ee;
  }}
  .m-label {{
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #9ad0ee;
  }}
  .m-val {{
    font-size: 29px;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.15;
  }}
  .m-val.alert {{
    color: #ffd36e;
  }}
  .m-col {{
    padding-left: 20px;
    border-left: 1px solid rgba(255,255,255,0.2);
  }}
  .cta-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 18px;
  }}
  .cta-btn {{
    display: inline-flex;
    align-items: center;
    gap: 16px;
    background: #d03b3b;
    color: #ffffff;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 32px;
    font-weight: 800;
    padding: 13px 26px;
    border-radius: 999px;
    letter-spacing: -0.015em;
  }}
  .law-info {{
    text-align: right;
  }}
  .law-num {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 31px;
    font-weight: 800;
    color: #ffffff;
  }}
  .law-sub {{
    font-size: 20px;
    font-weight: 600;
    color: #a9d5ee;
  }}
</style>
</head>
<body>
  <div class="slide">
    <div class="art-layer">
      <img src="{art_uri}" alt="Guará encontrando bilhete amarelo no para-brisa em Cubatão">
    </div>

    <div class="header-zone">
      <div class="brand-row">
        <div class="brand-mark">
          {LOGO_SVG}
          <div class="brand-text">
            <span class="brand-title">Voto a voto</span>
            <span class="brand-sub">Câmara de Cubatão</span>
          </div>
        </div>
        <span class="kicker-pill">Mexe no bolso</span>
      </div>

      <h1>Vaga na rua vai ser <span class="hl-box">paga</span> em Cubatão.</h1>
      <div class="sub-question">Quanto? Onde? Sem garantia contra furto. Teu vereador aprovou?</div>
    </div>

    <div class="footer-bar">
      <div class="meta-line">
        <div class="proposer">
          <img src="{prefeito_uri}" alt="Prefeito César">
          <div>
            <div class="m-label">Projeto do</div>
            <div class="m-val">Prefeito César</div>
          </div>
        </div>
        <div class="m-col">
          <div class="m-label">Começa em</div>
          <div class="m-val">Jan / 2027</div>
        </div>
        <div class="m-col">
          <div class="m-label">Preço e ruas</div>
          <div class="m-val alert">CMT e decreto</div>
        </div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">Arrasta e vê os votos →</div>
        <div class="law-info">
          <div class="law-num">Lei 4.451/2026</div>
          <div class="law-sub">Aprovada por 10 a 2</div>
        </div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_v2_votos(data):
    contra_html = "".join(
        person_html(p, "ring-nao", "✕", "badge-nao", "av-lg")
        for p in data["contra"]
    )
    sem_voto_html = "".join(
        person_html(p, "ring-sem", "–", "badge-sem", "av-sm", muted=True)
        for p in data["sem_voto"]
    )
    pres_html = person_html(data["presidente"], "ring-pres", "★", "badge-pres", "av-sm")
    afavor_html = "".join(
        person_html(p, "ring-sim", "✓", "badge-sim", "av-md")
        for p in data["afavor"]
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{FONT_HEAD}
<style>
{COMMON_BASE_CSS}
  .slide {{
    background: linear-gradient(180deg, #fceee3 0%, #fae3d0 65%, #f3c9aa 100%);
  }}
  .content {{
    position: relative;
    z-index: 2;
    padding: 40px 52px 0 52px;
  }}
  .top-hero {{
    margin-top: 18px;
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 24px;
    padding-bottom: 18px;
    border-bottom: 3px solid #154e70;
  }}
  h1 {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 60px;
    line-height: 1.02;
    letter-spacing: -0.035em;
    color: #10212e;
  }}
  .vote-sub {{
    margin-top: 8px;
    font-size: 28px;
    font-weight: 600;
    color: #364d5e;
  }}
  .placar-pill {{
    display: flex;
    align-items: baseline;
    gap: 14px;
    flex-shrink: 0;
  }}
  .pl-num {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 62px;
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.04em;
  }}
  .pl-num.sim {{ color: #1f8f3a; }}
  .pl-num.nao {{ color: #d03b3b; }}
  .pl-x {{
    font-size: 36px;
    font-weight: 800;
    color: #5b6d7a;
  }}
  .pl-lbl {{
    font-size: 19px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    display: block;
    text-align: center;
    margin-top: 2px;
  }}

  .band-contra {{
    margin-top: 22px;
    padding: 18px 24px 20px 24px;
    border-radius: 22px;
    background: rgba(208, 59, 59, 0.09);
    border-left: 8px solid #d03b3b;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
  }}
  .band-contra-info {{
    max-width: 300px;
  }}
  .band-kicker {{
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #d03b3b;
  }}
  .band-title {{
    margin-top: 6px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 38px;
    font-weight: 800;
    line-height: 1.08;
    color: #10212e;
  }}
  .band-contra-people {{
    display: flex;
    gap: 38px;
    padding-right: 18px;
  }}

  .sim-section {{
    margin-top: 22px;
  }}
  .sim-head {{
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 14px;
  }}
  .sim-bar-dot {{
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: #1f8f3a;
  }}
  .sim-head-txt {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 31px;
    font-weight: 800;
    color: #156d2a;
  }}
  .sim-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 18px 14px;
  }}

  .bottom-meta-group {{
    margin-top: 32px;
    padding-top: 24px;
    border-top: 2px solid rgba(21, 78, 112, 0.16);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
  }}
  .mini-cluster {{
    display: flex;
    align-items: center;
    gap: 20px;
  }}
  .mini-label-col {{
    display: flex;
    flex-direction: column;
    gap: 2px;
  }}
  .mini-tag {{
    font-size: 19px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #4f6270;
  }}
  .mini-tag.pres {{ color: #154e70; }}
  .mini-sub {{
    font-size: 21px;
    font-weight: 600;
    color: #344a5a;
  }}
  .mini-people {{
    display: flex;
    gap: 18px;
  }}

  .person {{
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
  }}
  .av-wrap {{
    position: relative;
    border-radius: 50%;
    padding: 4px;
  }}
  .av-lg .av-wrap {{ width: 144px; height: 144px; padding: 5px; }}
  .av-md .av-wrap {{ width: 118px; height: 118px; padding: 4px; }}
  .av-sm .av-wrap {{ width: 108px; height: 108px; padding: 4px; }}

  .ring-nao {{ background: #d03b3b; }}
  .ring-sim {{ background: #1f8f3a; }}
  .ring-sem {{ background: #7f8f9c; }}
  .ring-pres {{ background: #154e70; }}

  .av-img {{
    width: 100%;
    height: 100%;
    border-radius: 50%;
    object-fit: cover;
    object-position: center 18%;
    display: block;
    background: #e0eef5;
    border: 3px solid #fceee3;
  }}
  .av-img.muted {{
    filter: grayscale(100%) contrast(0.95) brightness(1.04);
  }}
  .av-badge {{
    position: absolute;
    right: -2px;
    bottom: -2px;
    width: 38px;
    height: 38px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-size: 20px;
    font-weight: 900;
    border: 3px solid #fceee3;
  }}
  .av-md .av-badge {{ width: 32px; height: 32px; font-size: 18px; }}
  .av-sm .av-badge {{ width: 28px; height: 28px; font-size: 15px; }}
  .badge-nao {{ background: #d03b3b; }}
  .badge-sim {{ background: #1f8f3a; }}
  .badge-sem {{ background: #647482; }}
  .badge-pres {{ background: #154e70; color: #ffd36e; }}

  .p-name {{
    margin-top: 7px;
    font-size: 25px;
    font-weight: 800;
    line-height: 1.1;
    color: #13222e;
    letter-spacing: -0.015em;
  }}
  .av-lg .p-name {{ font-size: 28px; }}
  .av-sm .p-name {{ font-size: 23px; }}

  .footer-bar {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 3;
    background: linear-gradient(180deg, #175478 0%, #103c58 100%);
    padding: 20px 52px 24px 52px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .f-src {{
    font-size: 24px;
    font-weight: 700;
    color: #d6ecf8;
  }}
  .f-src strong {{ color: #ffffff; }}
  .f-cta {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 26px;
    font-weight: 800;
    color: #ffd36e;
  }}
</style>
</head>
<body>
  <div class="slide">
    {SERRA_BG_SVG}
    <div class="content">
      <div class="brand-row">
        <div class="brand-mark">
          {LOGO_SVG}
          <div class="brand-text">
            <span class="brand-title">Voto a voto</span>
            <span class="brand-sub">Câmara de Cubatão</span>
          </div>
        </div>
        <span class="kicker-pill blue">Lei 4.451/2026</span>
      </div>

      <div class="top-hero">
        <div>
          <h1>Quem aprovou a vaga paga</h1>
          <div class="vote-sub">2ª discussão e redação final · 17/03/2026</div>
        </div>
        <div class="placar-pill">
          <div>
            <span class="pl-num sim">10</span>
            <span class="pl-lbl" style="color:#1f8f3a;">Sim</span>
          </div>
          <span class="pl-x">×</span>
          <div>
            <span class="pl-num nao">2</span>
            <span class="pl-lbl" style="color:#d03b3b;">Não</span>
          </div>
        </div>
      </div>

      <div class="band-contra">
        <div class="band-contra-info">
          <div class="band-kicker">Votaram contra</div>
          <div class="band-title">Só 2 disseram não</div>
        </div>
        <div class="band-contra-people">
          {contra_html}
        </div>
      </div>

      <div class="sim-section">
        <div class="sim-head">
          <span class="sim-bar-dot"></span>
          <span class="sim-head-txt">10 votaram a favor do estacionamento pago</span>
        </div>
        <div class="sim-grid">
          {afavor_html}
        </div>
      </div>

      <div class="bottom-meta-group">
        <div class="mini-cluster">
          <div class="mini-label-col">
            <span class="mini-tag">Sem voto registrado</span>
            <span class="mini-sub">não aparecem votando</span>
          </div>
          <div class="mini-people">
            {sem_voto_html}
          </div>
        </div>

        <div class="mini-cluster" style="padding-left:24px; border-left:2px solid rgba(21,78,112,0.16);">
          <div class="mini-label-col">
            <span class="mini-tag pres">Presidente</span>
            <span class="mini-sub">não vota</span>
          </div>
          <div class="mini-people">
            {pres_html}
          </div>
        </div>
      </div>
    </div>

    <div class="footer-bar">
      <div class="f-src">Fonte: <strong>resumo oficial da sessão de 17/03/2026</strong></div>
      <div class="f-cta">Arrasta: o que está na lei →</div>
    </div>
  </div>
</body>
</html>"""


def build_v2_slide3(data):
    art_uri = file_uri(ASSETS_DIR / "v2_slide3_art.jpg")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{FONT_HEAD}
<style>
{COMMON_BASE_CSS}
  .slide {{
    background: linear-gradient(180deg, #fceee3 0%, #fae7d7 60%, #f4d3b8 100%);
  }}
  .content {{
    position: relative;
    z-index: 2;
    padding: 42px 56px 0 56px;
  }}
  h1 {{
    margin-top: 20px;
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 62px;
    line-height: 1.04;
    letter-spacing: -0.035em;
    color: #10212e;
  }}
  h1 .hl {{ color: #d03b3b; }}

  .art-band {{
    margin: 14px -24px 12px -24px;
    height: 390px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }}
  .art-band img {{
    width: 790px;
    height: 444px;
    object-fit: cover;
    mix-blend-mode: multiply;
    -webkit-mask-image: radial-gradient(ellipse 76% 74% at 50% 50%, #000 62%, transparent 98%);
    mask-image: radial-gradient(ellipse 76% 74% at 50% 50%, #000 62%, transparent 98%);
  }}

  .two-cols {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 34px;
    margin-top: 14px;
  }}
  .col-head {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 25px;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding-bottom: 10px;
    margin-bottom: 16px;
    border-bottom: 4px solid #1f6a96;
    color: #154e70;
  }}
  .col-head.open {{
    border-bottom-color: #d03b3b;
    color: #d03b3b;
  }}
  .list {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
  .list li {{
    font-size: 31px;
    font-weight: 500;
    line-height: 1.24;
    color: #1e3140;
    padding-left: 26px;
    position: relative;
  }}
  .list li::before {{
    content: "•";
    position: absolute;
    left: 0;
    top: -1px;
    font-weight: 900;
    color: #1f6a96;
  }}
  .list.open li::before {{
    content: "?";
    color: #d03b3b;
    font-weight: 800;
  }}
  .list li strong {{
    color: #10212e;
    font-weight: 800;
  }}

  .risk-strip {{
    margin-top: 30px;
    padding: 20px 26px;
    border-radius: 18px;
    background: rgba(208, 59, 59, 0.11);
    border-left: 8px solid #d03b3b;
  }}
  .risk-title {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 31px;
    font-weight: 800;
    color: #b52b2b;
  }}
  .risk-text {{
    margin-top: 6px;
    font-size: 30px;
    font-weight: 600;
    line-height: 1.26;
    color: #13222e;
  }}

  .footer-bar {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 3;
    background: linear-gradient(180deg, #175478 0%, #103c58 100%);
    padding: 22px 56px 26px 56px;
    border-top: 5px solid #d03b3b;
  }}
  .f-question {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    font-size: 32px;
    font-weight: 800;
    color: #ffffff;
  }}
  .f-question span {{ color: #ffd36e; }}
  .f-meta {{
    margin-top: 8px;
    display: flex;
    justify-content: space-between;
    font-size: 23px;
    font-weight: 600;
    color: #b4dcf2;
  }}
  .f-meta strong {{ color: #ffffff; }}
</style>
</head>
<body>
  <div class="slide">
    <div class="content">
      <div class="brand-row">
        <div class="brand-mark">
          {LOGO_SVG}
          <div class="brand-text">
            <span class="brand-title">Voto a voto</span>
            <span class="brand-sub">Câmara de Cubatão</span>
          </div>
        </div>
        <span class="kicker-pill">Lei 4.451/2026</span>
      </div>

      <h1>O que está na lei — e o que ficou <span class="hl">no escuro</span></h1>

      <div class="art-band">
        <img src="{art_uri}" alt="Guará com lupa olhando mapa em branco">
      </div>

      <div class="two-cols">
        <div>
          <div class="col-head">Já está definido</div>
          <ul class="list">
            <li>Começa em <strong>1º/01/2027</strong></li>
            <li>Pode passar pra <strong>empresa privada</strong></li>
            <li>Isento até <strong>15 min</strong> em farmácias</li>
          </ul>
        </div>
        <div>
          <div class="col-head open">Ninguém disse ainda</div>
          <ul class="list open">
            <li><strong>Quais ruas</strong> (a CMT vai escolher)</li>
            <li><strong>Quanto custa</strong> (sai por decreto)</li>
            <li><strong>Dias e horários</strong> da cobrança</li>
          </ul>
        </div>
      </div>

      <div class="risk-strip">
        <div class="risk-title">E se roubarem ou danificarem o carro na vaga?</div>
        <div class="risk-text">Prefeitura e empresa não indenizam — só se provar culpa direta da empresa.</div>
      </div>
    </div>

    <div class="footer-bar">
      <div class="f-question">Tu apoia pagar pra parar na rua? <span>Fala nos comentários.</span></div>
      <div class="f-meta">
        <span>Fonte: Lei 4.451/2026 · Diário Oficial 27/03/2026</span>
        <strong>votoavoto.surge.sh</strong>
      </div>
    </div>
  </div>
</body>
</html>"""


def find_edge() -> str:
    for p in EDGE_PATHS:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Microsoft Edge or Chrome not found.")


def render_html_to_png(edge_exe: str, html_path: Path, png_path: Path):
    cmd = [
        edge_exe,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--window-size=1080,1350",
        "--virtual-time-budget=6000",
        f"--screenshot={str(png_path)}",
        file_uri(html_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if res.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"Failed rendering {html_path.name}: {res.stderr}")


def main():
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    OUT_V1.mkdir(parents=True, exist_ok=True)
    OUT_V2.mkdir(parents=True, exist_ok=True)

    data = load_vote_50()
    edge = find_edge()

    slides = [
        (HTML_DIR / "v1_1_capa.html", OUT_V1 / "1_capa.png", build_v1_capa(data)),
        (HTML_DIR / "v1_2_votos.html", OUT_V1 / "2_votos.png", build_v1_votos(data)),
        (HTML_DIR / "v1_3_o-que-falta.html", OUT_V1 / "3_o-que-falta.png", build_v1_slide3(data)),
        (HTML_DIR / "v2_1_capa.html", OUT_V2 / "1_capa.png", build_v2_capa(data)),
        (HTML_DIR / "v2_2_votos.html", OUT_V2 / "2_votos.png", build_v2_votos(data)),
        (HTML_DIR / "v2_3_e-agora.html", OUT_V2 / "3_e-agora.png", build_v2_slide3(data)),
    ]

    for html_path, png_path, content in slides:
        html_path.write_text(content, encoding="utf-8")
        render_html_to_png(edge, html_path, png_path)
        print(f"Rendered: {png_path.relative_to(ROOT)}")

    print("Conferencia dados.json:")
    print("  CONTRA (2):", [p["nome"] for p in data["contra"]])
    print("  A FAVOR (10):", [p["nome"] for p in data["afavor"]])
    print("  SEM VOTO REGISTRADO (2):", [p["nome"] for p in data["sem_voto"]])
    print("  PRESIDENTE (1):", data["presidente"]["nome"])


if __name__ == "__main__":
    main()
