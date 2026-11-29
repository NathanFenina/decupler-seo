#!/usr/bin/env python3
"""État court du projet, lu au début de chaque session : on remplace, on n'empile pas.

    python3 etat_court.py ecrire       # réécrit le bloc automatique de memoire/etat.md
    python3 etat_court.py verifier     # code 1 si l'état est trop long ou périmé

`memoire/etat.md` tient sur un écran. Le bloc automatique (entre marqueurs) est
recalculé à chaque appel à partir des fichiers versionnés du projet : version de la
méthode, dernière routine, mesures J+28 en retard, règles tirées des mesures,
relectures sous le seuil, retours humains pas encore dans un skill, lignes à valider.
La section « En cours et prochaine étape », écrite à la main, est **remplacée** à chaque
fin de session (15 lignes au plus) : l'historique vit dans git, les décisions dans
`memoire/decisions.md`, pas ici.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import racine_projet  # noqa: E402

DEBUT = "<!-- etat_court.py : début (bloc réécrit à chaque appel, ne pas éditer) -->"
FIN = "<!-- etat_court.py : fin -->"
MANUEL = "## En cours et prochaine étape"
LIGNES_MAX = 60
LIGNES_MANUEL_MAX = 15
AGE_MAX_JOURS = 8
GABARIT_MANUEL = (f"{MANUEL}\n\n_(remplacer à chaque fin de session : ce qui est en cours, la prochaine "
                  "étape, ce qui attend l'humain ; 15 lignes au plus)_\n")


def lire_csv(chemin: Path) -> list[dict]:
    if not chemin.is_file():
        return []
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def bloc_auto(racine: Path) -> list[str]:
    auj = dt.date.today().isoformat()
    lignes = [DEBUT, "", f"_Calculé le {auj}._", ""]
    version = racine / ".claude" / "decupler-seo" / "VERSION"
    lignes.append(f"- Méthode : {version.read_text(encoding='utf-8').strip() if version.is_file() else 'non embarquée'}")
    runs = sorted((racine / "rapports" / "runs").glob("*.md")) if (racine / "rapports" / "runs").is_dir() else []
    lignes.append(f"- Dernière routine : {runs[-1].stem if runs else 'aucune inscrite'}")
    journal = lire_csv(racine / "journal" / "modifications.csv")
    en_retard = [l for l in journal if not l.get("verdict") and l.get("date_mesure") and l["date_mesure"] <= auj]
    en_cours = [l for l in journal if not l.get("verdict") and l.get("date_mesure", "") > auj]
    lignes.append(f"- Modifications : {len(journal)} journalisées, {len(en_cours)} en mesure, "
                  f"{len(en_retard)} mesures J+28 en retard")
    appr = racine / "memoire" / "apprentissages.md"
    regles = [l for l in appr.read_text(encoding="utf-8").splitlines() if l.startswith("- `")] if appr.is_file() else []
    lignes.append(f"- Règles tirées des mesures : {len(regles)}" + (" (`memoire/apprentissages.md`)" if regles else ""))
    for r in regles[:4]:
        lignes.append(f"  {r}")
    derniers: dict[str, dict] = {}
    for l in lire_csv(racine / "journal" / "relectures.csv"):
        derniers[l["page"].rstrip("/").lower()] = l
    sous = [l for l in derniers.values() if l.get("decision") != "publiable"]
    lignes.append(f"- Relectures : {len(derniers)} page(s) relue(s), {len(sous)} sous le seuil")
    for l in sous[:4]:
        lignes.append(f"  - {l['page']} : {l['note']}/100, tour {l['tour']} ({l['decision']})")
    retours = racine / "memoire" / "retours.md"
    attente = 0
    if retours.is_file():
        attente = sum(1 for l in retours.read_text(encoding="utf-8").splitlines()
                      if l.startswith("|") and ("à réinjecter" in l or "à remonter" in l))
    lignes.append(f"- Retours humains pas encore dans un skill : {attente}")
    av = racine / "rapports" / "a-valider.md"
    n_av = sum(1 for l in av.read_text(encoding="utf-8").splitlines() if l.startswith("- ")) if av.is_file() else 0
    lignes.append(f"- Lignes dans `rapports/a-valider.md` : {n_av}")
    lignes += ["", FIN]
    return lignes


def cmd_ecrire(a) -> int:
    racine = racine_projet()
    f = racine / "memoire" / "etat.md"
    actuel = f.read_text(encoding="utf-8") if f.is_file() else ""
    manuel = actuel.split(MANUEL, 1)[1] if MANUEL in actuel else None
    manuel_txt = (MANUEL + manuel).rstrip() + "\n" if manuel is not None else GABARIT_MANUEL
    if a.en_cours:
        corps = "\n".join(f"- {x.strip()}" for x in a.en_cours.split("|") if x.strip())
        manuel_txt = f"{MANUEL}\n\n{corps}\n"
    texte = ("# État du projet\n\nLu au début de chaque session. Il **remplace** l'état précédent : "
             "rien ne s'empile ici.\n\n" + "\n".join(bloc_auto(racine)) + "\n\n" + manuel_txt)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(texte, encoding="utf-8")
    print(f"  memoire/etat.md réécrit ({texte.count(chr(10))} lignes).")
    return cmd_verifier(a, silencieux_ok=True)


def cmd_verifier(a, silencieux_ok: bool = False) -> int:
    f = racine_projet() / "memoire" / "etat.md"
    if not f.is_file():
        print("  memoire/etat.md absent : python3 .claude/decupler-seo/scripts/etat_court.py ecrire")
        return 1
    texte = f.read_text(encoding="utf-8")
    problemes = []
    if texte.count("\n") > LIGNES_MAX:
        problemes.append(f"{texte.count(chr(10))} lignes (au plus {LIGNES_MAX}) : remplacer, ne pas empiler")
    if MANUEL in texte:
        manuel = [l for l in texte.split(MANUEL, 1)[1].splitlines() if l.strip()]
        if len(manuel) > LIGNES_MANUEL_MAX:
            problemes.append(f"section « En cours » de {len(manuel)} lignes (au plus {LIGNES_MANUEL_MAX})")
    m = re.search(r"_Calculé le (\d{4}-\d{2}-\d{2})\._", texte)
    if not m:
        problemes.append("bloc automatique absent")
    elif (dt.date.today() - dt.date.fromisoformat(m.group(1))).days > AGE_MAX_JOURS:
        problemes.append(f"calculé le {m.group(1)}, plus de {AGE_MAX_JOURS} jours")
    if problemes:
        print("  memoire/etat.md : " + " ; ".join(problemes))
        return 1
    if not silencieux_ok:
        print("  memoire/etat.md : court et à jour.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="État court du projet")
    sp = p.add_subparsers(dest="commande", required=True)
    e = sp.add_parser("ecrire")
    e.add_argument("--en-cours", help="remplace la section « En cours » ; éléments séparés par « | »")
    sp.add_parser("verifier")
    a = p.parse_args()
    return cmd_ecrire(a) if a.commande == "ecrire" else cmd_verifier(a)


if __name__ == "__main__":
    sys.exit(main())
