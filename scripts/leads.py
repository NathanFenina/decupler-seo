#!/usr/bin/env python3
"""Leads réels : de la feuille de suivi du client à donnees/leads.csv, sans donnée personnelle.

Usage :
    python3 leads.py importer --csv export.csv     # export de la feuille (Google Sheets, Excel…)
    python3 leads.py resume [--json]                # leads par mois, par source déclarée, par statut

La feuille de suivi reste la source : chaque import réécrit donnees/leads.csv en
entier. Seules les colonnes utiles à la mesure sont gardées (date, page, source,
statut, montant, numéro de ligne) : jamais de nom, de téléphone ni d'e-mail.

Colonnes reconnues dans l'export (en-têtes, sans tenir compte de la casse) :
    date       « 1er contact », « date »
    source     « source », « canal », « comment nous avez-vous connus »
    statut     « statut », « étape »
    montant    « montant », « CA », « chiffre d'affaires »
    numéro     « N° », « id »
    prompt     « prompt »
Surcharge possible par la config : mesure.leads_colonne_<champ> (ex. leads_colonne_date: "Reçu le").

Statuts ramenés à : lead, qualifie, rdv, devis, signe, perdu (« pas un lead » est écarté).
Sources ramenées à : ia, google, moteurs, whatsapp, formulaire, linkedin,
recommandation, direct, site (« page … », qui donne aussi la page), autre, inconnue.

Bibliothèque standard uniquement.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import lire_valeur, racine_projet  # noqa: E402

CHAMPS = ["id", "date", "page", "source", "source_declaree", "statut", "montant", "prompt_id"]

EN_TETES = {
    "date": ("1er contact", "premier contact", "date"),
    "source": ("comment nous avez-vous connus", "source", "canal"),
    "statut": ("statut", "étape", "etape"),
    "montant": ("montant", "chiffre d'affaires", "ca"),
    "id": ("n°", "no", "id", "numéro", "numero"),
    "prompt_id": ("prompt",),
}

SOURCES = [
    ("ia", r"chatgpt|openai|perplexity|gemini|claude|copilot|\bia\b|\bai\b"),
    ("google", r"google|recherche"),
    ("moteurs", r"bing|yahoo|duckduckgo|ecosia|qwant"),
    ("whatsapp", r"whatsapp"),
    ("formulaire", r"formulaire|form\b|contact"),
    ("linkedin", r"linkedin"),
    ("recommandation", r"ami|bouche|recommand|partenaire|réseau|reseau|client"),
    ("direct", r"direct"),
]

STATUTS = [
    (None, r"pas un lead|spam|démarchage|demarchage"),
    ("signe", r"sign|gagn|client|won"),
    ("devis", r"devis|proposition|quote"),
    ("rdv", r"rdv|rendez|appel|call|meeting"),
    ("perdu", r"perdu|lost|abandon|sans suite"),
    ("qualifie", r"qualif|relanc|en cours|chaud"),
]


def _norme(t: str) -> str:
    return re.sub(r"\s+", " ", (t or "").strip().lower())


def colonnes(entetes: list[str], surcharge: dict | None = None) -> dict[str, str]:
    """Champ → en-tête de l'export. La surcharge de la config prime."""
    surcharge = surcharge or {}
    sortie: dict[str, str] = {}
    normes = {_norme(e): e for e in entetes}
    for champ, candidats in EN_TETES.items():
        if surcharge.get(champ) and _norme(surcharge[champ]) in normes:
            sortie[champ] = normes[_norme(surcharge[champ])]
            continue
        for c in candidats:
            exact = [e for n, e in normes.items() if n == c]
            # Les candidats courts (« ca », « id », « no ») ne valent qu'en entier : « ca » n'est pas « canal ».
            debut = [e for n, e in normes.items() if len(c) > 3 and n.startswith(c)]
            if exact or debut:
                sortie[champ] = (exact or debut)[0]
                break
    return sortie


def date_iso(t: str) -> str:
    t = (t or "").strip()
    if m := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", t):
        return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}"
    if m := re.fullmatch(r"(\d{1,2})/(\d{4})", t):
        return f"{m[2]}-{int(m[1]):02d}"
    if re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", t):
        return t
    return ""


def source(t: str) -> tuple[str, str]:
    """(famille, page). « Page création de société » : le lead est arrivé par le site, sur
    cette page ; la famille est alors « site » (canal d'arrivée inconnu, page connue)."""
    n = _norme(t)
    page = ""
    if n.startswith("page "):
        page = t.strip()[5:].strip()
        return "site", page
    for famille, motif in SOURCES:
        if re.search(motif, n):
            return famille, page
    return ("autre" if n and n not in ("?", "—", "-") else "inconnue"), page


def statut(t: str) -> str | None:
    n = _norme(t)
    for nom, motif in STATUTS:
        if re.search(motif, n):
            return nom
    return "lead"


def montant(t: str) -> str:
    chiffres = re.sub(r"[^\d,.]", "", t or "").replace(",", ".")
    try:
        return f"{float(chiffres):.0f}" if chiffres else ""
    except ValueError:
        return ""


def convertir(lignes: list[dict], surcharge: dict | None = None) -> list[dict]:
    if not lignes:
        return []
    entetes = list(dict.fromkeys(k for l in lignes for k in l.keys() if k))
    col = colonnes(entetes, surcharge)
    sortie = []
    for i, l in enumerate(lignes, 1):
        brut = {k: (l.get(v) or "") for k, v in col.items()}
        if not any(brut.values()):
            continue
        st = statut(brut.get("statut", ""))
        if st is None:
            continue
        fam, page = source(brut.get("source", ""))
        sortie.append({
            "id": brut.get("id") or str(i),
            "date": date_iso(brut.get("date", "")),
            "page": page,
            "source": fam,
            "source_declaree": brut.get("source", "").strip()[:80],
            "statut": st,
            "montant": montant(brut.get("montant", "")),
            "prompt_id": brut.get("prompt_id", "").strip(),
        })
    return sortie


def resume(lignes: list[dict]) -> dict:
    return {
        "total": len(lignes),
        "par_source": dict(Counter(l["source"] for l in lignes).most_common()),
        "par_statut": dict(Counter(l["statut"] for l in lignes).most_common()),
        "par_mois": dict(sorted(Counter(l["date"][:7] for l in lignes if l["date"]).items())),
        "signes": sum(1 for l in lignes if l["statut"] == "signe"),
        "montant_signe": sum(float(l["montant"] or 0) for l in lignes if l["statut"] == "signe"),
    }


def cmd_importer(a, racine: Path) -> int:
    texte = Path(a.csv).read_text(encoding="utf-8-sig")
    lignes = list(csv.DictReader(io.StringIO(texte)))
    surcharge = {c: lire_valeur(f"mesure.leads_colonne_{c}") for c in EN_TETES}
    sortie = convertir(lignes, {k: v for k, v in surcharge.items() if v})
    f = racine / "donnees" / "leads.csv"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=CHAMPS)
        w.writeheader()
        w.writerows(sortie)
    r = resume(sortie)
    print(f"  {r['total']} lead(s) → {f} (écartés : {len(lignes) - r['total']})")
    print(f"  par source : {r['par_source']}")
    print(f"  par statut : {r['par_statut']}")
    return 0


def cmd_resume(a, racine: Path) -> int:
    f = racine / "donnees" / "leads.csv"
    if not f.is_file():
        print("Pas de donnees/leads.csv : lancer d'abord leads.py importer.")
        return 1
    r = resume(list(csv.DictReader(f.open(encoding="utf-8"))))
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        for k, v in r.items():
            print(f"  {k:<14} {v}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("importer")
    i.add_argument("--csv", required=True)
    i.set_defaults(f=cmd_importer)
    r = sp.add_parser("resume")
    r.add_argument("--json", action="store_true")
    r.set_defaults(f=cmd_resume)
    a = p.parse_args()
    return a.f(a, racine_projet())


if __name__ == "__main__":
    sys.exit(main())
