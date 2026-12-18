"""PDFs da Camara baixados por uma pessoa no PC -> data/indice.json e data/texto/.

O site da Camara pede captcha pro GitHub Actions. O script do PC (pc/documentos.ps1) consulta os Dados Abertos da
Camara, abre a pagina do documento novo e, quando a pessoa baixa o PDF, manda pro branch 'entrada':
    entrada/<id>.pdf e entrada/<id>.json  {"url", "subtipo", "numero", "ano", "data_sessao", "autor", "ementa"}
O coleta.yml roda este passo antes da coleta e apaga o branch depois de gravar. Arquivo fora do padrao e recusado.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from . import legisoft as LS
from .coletor import MAX_PDF_BYTES, Coletor


def ficha(meta: dict) -> dict:
    """{"url", "titulo", "secao"} no formato do indice. ValueError se a ficha nao for de documento da Camara."""
    url, sub = str(meta.get("url") or ""), str(meta.get("subtipo") or "").strip()
    if not LS.eh_documento(url):
        raise ValueError("endereco nao e de documento da Camara")
    num, ano = int(meta.get("numero") or 0), int(meta.get("ano") or 0)
    if num < 1 or f"-{num}-{ano}-" not in url:
        raise ValueError("numero e ano nao batem com o endereco")
    s = sub.lower()
    tipo = "EXTRAORDINÁRIA" if "extraordin" in s else "ORDINÁRIA"
    if s.startswith("resumo da sess"):
        d = date.fromisoformat(str(meta.get("data_sessao") or ""))  # a data do resumo organiza as sessoes
        return {"url": url, "titulo": f"RESUMO DA {num}ª SESSÃO {tipo} - {d:%d/%m/%Y}", "secao": "resumo"}
    if s.startswith("pauta"):
        return {"url": url, "titulo": f"PAUTA DA {num}ª SESSÃO {tipo}", "secao": "pauta"}
    if s.startswith(("projeto", "veto")):
        ementa = re.sub(r"\s+", " ", str(meta.get("ementa") or "")).strip()[:1500]
        autor = re.sub(r"\s+", " ", str(meta.get("autor") or "")).strip()[:200]
        doc = {"url": url, "titulo": ementa if ementa and s.startswith("projeto") else f"{sub} Nº {num}/{ano}", "secao": "projetos"}
        if autor and autor.lower() != "importado":
            doc["autor"] = autor  # autoria oficial: vale mais que a deduzida da assinatura do PDF
        return doc
    raise ValueError(f"tipo de documento nao usado: {sub!r}")


def importar(pasta: Path, dados: Path) -> dict:
    c = Coletor(dados)
    rel = {"novos": [], "recusados": []}
    for arq in sorted(Path(pasta).glob("*.json")):
        pdf = arq.with_suffix(".pdf")
        try:
            doc = ficha(json.loads(arq.read_text("utf-8-sig")))
            if not re.fullmatch(r"\d{1,12}", arq.stem) or not doc["url"].endswith(f"-{arq.stem}"):
                raise ValueError("nome do arquivo nao bate com o endereco")
            if doc["url"] in c.indice:
                continue
            if pdf.stat().st_size > MAX_PDF_BYTES:
                raise ValueError("PDF maior que o limite")
            conteudo = pdf.read_bytes()
            if b"%PDF-" not in conteudo[:1024]:
                raise ValueError("o arquivo nao e PDF")
            meta = c.registrar(doc, conteudo)
        except Exception as e:  # noqa: BLE001 - um arquivo ruim nao derruba os outros
            rel["recusados"].append(f"{arq.name}: {e}")
            continue
        c.indice[doc["url"]] = meta
        c.salvar_indice()
        rel["novos"].append(meta["titulo"])
    print(f"importados do PC: {len(rel['novos'])}; recusados: {len(rel['recusados'])}")
    for t in rel["novos"]:
        print(f"  + {t}")
    for t in rel["recusados"]:
        print(f"  ! {t}")
    return rel
