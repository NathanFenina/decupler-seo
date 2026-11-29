#!/usr/bin/env python3
"""Relecture notée sur 100 avant publication, et boucle de correction jusqu'au seuil.

Chaque passage de l'agent `seo-relecteur` sur une page s'inscrit ici : la note, le
détail du barème, les points bloquants et les corrections demandées. Le script
décide de la suite, pour que la règle ne dépende pas de la bonne volonté de la
session :

- note au-dessus du seuil (85 par défaut) et aucun point bloquant : la page peut partir ;
- en dessous, la session corrige et relance la relecture (tour suivant) ;
- au troisième tour encore sous le seuil, la page ne part pas : elle remonte à
  l'humain avec ses points bloquants (ligne dans `rapports/a-valider.md`).

    python3 relecture.py noter --page /guide-x/ --axes "verite=18,structure=12,concret=16,fluidite=13,voix=14,ton=12" \\
        --corrections "H2 2 sans réponse en première phrase | chiffre « 3 semaines » absent de faits.md"
    python3 relecture.py noter --page /guide-x/ --note 88 --corrections "…"
    python3 relecture.py verifier --page /guide-x/     # 0 : publiable ; 1 : à corriger ; 3 : à remonter
    python3 relecture.py etat [--depuis 2026-11-25] [--json]

Barème (somme = 100) : vérité et sources 20, réponse et structure 15, authenticité et
concret 20, fluidité et rythme 15, voix et règles du client 15, ton et conversion 15.
Un point bloquant (chiffre hors de `memoire/faits.md`, preuve inventée, tiret cadratin,
formule d'attribution ou de franchise, interdit de la marque) plafonne la note à 60.

Réglages dans `decupler-seo.config.yml` : `relecture.seuil` (85), `relecture.tours_max` (3).
Journal : `journal/relectures.csv`, versionné avec le projet.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import lire_valeur, racine_projet  # noqa: E402

COLONNES = ["date", "page", "tour", "note", "seuil", "axes", "bloquants", "corrections",
            "relecteur", "decision"]
BAREME = {"verite": 20, "structure": 15, "concret": 20, "fluidite": 15, "voix": 15, "ton": 15}
LIBELLES = {"verite": "vérité et sources", "structure": "réponse et structure",
            "concret": "authenticité et concret", "fluidite": "fluidité et rythme",
            "voix": "voix et règles du client", "ton": "ton et conversion"}
PLAFOND_BLOQUANT = 60
CODES = {"publiable": 0, "à corriger": 1, "à remonter": 3}


def reglage(cle: str, defaut: int) -> int:
    try:
        return int(float(lire_valeur(f"relecture.{cle}", str(defaut)) or defaut))
    except ValueError:
        return defaut


def chemin_journal() -> Path:
    return racine_projet() / "journal" / "relectures.csv"


def lire() -> list[dict]:
    f = chemin_journal()
    if not f.is_file():
        return []
    with open(f, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def ajouter_ligne(ligne: dict) -> None:
    f = chemin_journal()
    f.parent.mkdir(parents=True, exist_ok=True)
    neuf = not f.is_file()
    with open(f, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLONNES)
        if neuf:
            w.writeheader()
        w.writerow(ligne)


def normaliser_page(page: str) -> str:
    return page.strip().rstrip("/").lower() or "/"


def cycle(lignes: list[dict], page: str) -> list[dict]:
    """Les passages de la page depuis sa dernière sortie « publiable » : le cycle en cours."""
    cle = normaliser_page(page)
    passages = [l for l in lignes if normaliser_page(l["page"]) == cle]
    for i in range(len(passages) - 1, -1, -1):
        if passages[i]["decision"] == "publiable":
            return passages[i + 1:]
    return passages


def lire_axes(texte: str) -> dict[str, int]:
    axes: dict[str, int] = {}
    for morceau in filter(None, (m.strip() for m in texte.split(","))):
        nom, _, valeur = morceau.partition("=")
        nom = nom.strip().lower()
        if nom not in BAREME:
            raise SystemExit(f"  Axe inconnu : {nom}. Axes : {', '.join(BAREME)}")
        v = int(float(valeur))
        if not 0 <= v <= BAREME[nom]:
            raise SystemExit(f"  {nom} = {v} : doit être entre 0 et {BAREME[nom]}")
        axes[nom] = v
    return axes


def decider(note: int, bloquants: str, tour: int, seuil: int, tours_max: int) -> str:
    if note >= seuil and not bloquants.strip():
        return "publiable"
    return "à remonter" if tour >= tours_max else "à corriger"


def remonter(page: str, note: int, seuil: int, bloquants: str, corrections: str, tours: int) -> None:
    f = racine_projet() / "rapports" / "a-valider.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    entete = "" if f.is_file() else "# À valider\n\n"
    points = bloquants or corrections or "à préciser par le relecteur"
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(f"{entete}- {dt.date.today().isoformat()} · **{page}** : relecture sous le seuil après "
                 f"{tours} tours ({note}/100, seuil {seuil}). Points bloquants : {points}. "
                 "La page ne part pas sans décision humaine.\n")


def cmd_noter(a) -> int:
    seuil = a.seuil or reglage("seuil", 85)
    tours_max = reglage("tours_max", 3)
    axes = lire_axes(a.axes) if a.axes else {}
    if axes and len(axes) != len(BAREME):
        manquants = ", ".join(k for k in BAREME if k not in axes)
        raise SystemExit(f"  Barème incomplet, axes manquants : {manquants}")
    if a.note is None and not axes:
        raise SystemExit("  Donner --note ou --axes (les six axes du barème).")
    note = sum(axes.values()) if axes else int(a.note)
    if axes and a.note is not None and int(a.note) != note:
        raise SystemExit(f"  --note {a.note} ne correspond pas à la somme des axes ({note}).")
    if a.bloquants.strip():
        note = min(note, PLAFOND_BLOQUANT)
    lignes = lire()
    tour = len(cycle(lignes, a.page)) + 1
    decision = decider(note, a.bloquants, tour, seuil, tours_max)
    ajouter_ligne({"date": a.date or dt.date.today().isoformat(), "page": a.page, "tour": tour,
                   "note": note, "seuil": seuil,
                   "axes": ";".join(f"{k}={v}" for k, v in axes.items()),
                   "bloquants": a.bloquants.strip(), "corrections": a.corrections.strip(),
                   "relecteur": a.relecteur, "decision": decision})
    print(f"  {a.page} · tour {tour}/{tours_max} · {note}/100 (seuil {seuil}) → {decision}")
    if axes:
        faibles = sorted(axes, key=lambda k: axes[k] / BAREME[k])[:2]
        print("  Axes les plus faibles : " + ", ".join(f"{LIBELLES[k]} {axes[k]}/{BAREME[k]}" for k in faibles))
    if decision == "à corriger":
        print("  Corriger les points relevés, relancer seo-relecteur, puis noter le tour suivant.")
    elif decision == "à remonter":
        remonter(a.page, note, seuil, a.bloquants.strip(), a.corrections.strip(), tour)
        print("  Trois tours sous le seuil : la page ne part pas. Ligne ajoutée à rapports/a-valider.md.")
    return CODES[decision]


def cmd_verifier(a) -> int:
    passages = [l for l in lire() if normaliser_page(l["page"]) == normaliser_page(a.page)]
    if not passages:
        print(f"  {a.page} : aucune relecture inscrite. Lancer seo-relecteur, puis relecture.py noter.")
        return 1
    d = passages[-1]
    print(f"  {a.page} : tour {d['tour']}, {d['note']}/100 (seuil {d['seuil']}) → {d['decision']}")
    return CODES.get(d["decision"], 1)


def cmd_etat(a) -> int:
    pages: dict[str, dict] = {}
    for l in lire():
        if a.depuis and l["date"] < a.depuis:
            continue
        pages[normaliser_page(l["page"])] = l
    sous = [l for l in pages.values() if l["decision"] != "publiable"]
    if a.json:
        print(json.dumps({"pages": len(pages), "publiables": len(pages) - len(sous),
                          "sous_le_seuil": [{k: l[k] for k in ("page", "tour", "note", "seuil", "decision")}
                                            for l in sous]}, ensure_ascii=False, indent=1))
        return 0
    if not pages:
        print("  Aucune relecture inscrite" + (f" depuis le {a.depuis}" if a.depuis else "") + ".")
        return 0
    print(f"  {len(pages)} page(s) relue(s), {len(pages) - len(sous)} publiable(s), {len(sous)} sous le seuil")
    for l in sorted(pages.values(), key=lambda x: x["date"]):
        print(f"   · {l['date']} {l['page']} : tour {l['tour']}, {l['note']}/100 → {l['decision']}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Relecture notée et boucle jusqu'au seuil")
    sp = p.add_subparsers(dest="commande", required=True)
    n = sp.add_parser("noter")
    n.add_argument("--page", required=True, help="URL, chemin ou fichier relu")
    n.add_argument("--note", type=int)
    n.add_argument("--axes", default="", help="verite=..,structure=..,concret=..,fluidite=..,voix=..,ton=..")
    n.add_argument("--bloquants", default="", help="points bloquants, séparés par « | »")
    n.add_argument("--corrections", default="", help="corrections demandées, séparées par « | »")
    n.add_argument("--relecteur", default="seo-relecteur")
    n.add_argument("--seuil", type=int)
    n.add_argument("--date")
    v = sp.add_parser("verifier")
    v.add_argument("--page", required=True)
    e = sp.add_parser("etat")
    e.add_argument("--depuis")
    e.add_argument("--json", action="store_true")
    a = p.parse_args()
    return {"noter": cmd_noter, "verifier": cmd_verifier, "etat": cmd_etat}[a.commande](a)


if __name__ == "__main__":
    sys.exit(main())
