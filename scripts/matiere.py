#!/usr/bin/env python3
"""Matière première : jamais de page blanche.

Un contenu qui se distingue part de ce que l'IA ne peut pas inventer : un appel avec le
fondateur ou un client, un webinaire, un podcast, une démo, une réunion de vente, une vidéo.
Ce script range ces transcriptions, les rend cherchables, et dit lesquelles n'ont pas encore
servi. L'agent en tire ensuite les citations, chiffres, objections et questions (pour les
briefs, la FAQ, `memoire/faits.md`).

    python3 matiere.py ajouter --fichier appel.txt --type appel --sujet "onboarding client X"
    python3 matiere.py ajouter --youtube https://www.youtube.com/watch?v=… --sujet "webinaire GEO"
    python3 matiere.py chercher "facture électronique" [--contexte 2]
    python3 matiere.py inutilisee
    python3 matiere.py utilisee --id M007 --page /guide-facture-electronique/

Rangement :
- transcription brute : `donnees/prive/matiere/` (hors du dépôt : noms, voix, données des
  personnes présentes) ;
- index sans donnée personnelle : `recherche/matiere/index.csv` (id, date, type, sujet, mots,
  fichier, utilise_dans) ;
- extraction faite par l'agent, anonymisée : `recherche/matiere/<id>.md` (citations sans nom,
  chiffres sourcés « appel du JJ/MM », objections, questions, angles).

Types : appel, webinaire, podcast, video, demo, vente, support, note-vocale, autre.
Les transcriptions Fireflies, Granola ou Riverside s'exportent en texte et passent par --fichier ;
--youtube passe par youtube.py (sous-titres, sinon analyse par Gemini).
Sans dépendance.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import racine_projet  # noqa: E402

CHAMPS = ["id", "date", "type", "sujet", "mots", "fichier", "utilise_dans"]
TYPES = {"appel", "webinaire", "podcast", "video", "demo", "vente", "support", "note-vocale", "autre"}


def prochain_id(index: list[dict]) -> str:
    nums = [int(r["id"][1:]) for r in index if re.fullmatch(r"M\d+", r.get("id", ""))]
    return f"M{(max(nums) + 1) if nums else 1:03d}"


def extraits(texte: str, motif: str, contexte: int = 1) -> list[str]:
    """Les passages qui contiennent le motif (insensible à la casse et aux accents simples), avec
    `contexte` phrases autour."""
    morceaux = [m.strip() for m in re.split(r"(?<=[.!?…])\s+|\n+", texte) if m.strip()]
    rx = re.compile(re.escape(motif), re.I)
    sortie = []
    for i, m in enumerate(morceaux):
        if rx.search(m):
            sortie.append(" ".join(morceaux[max(0, i - contexte):i + contexte + 1]))
    return sortie


def lire_index(racine: Path) -> list[dict]:
    f = racine / "recherche" / "matiere" / "index.csv"
    if not f.exists():
        return []
    with f.open(encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def ecrire_index(racine: Path, lignes: list[dict]) -> None:
    f = racine / "recherche" / "matiere" / "index.csv"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=CHAMPS, extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)


def dossier_brut(racine: Path) -> Path:
    prive = racine / "donnees" / "prive"
    d = prive / "matiere"
    d.mkdir(parents=True, exist_ok=True)
    gi = prive / ".gitignore"
    if not gi.exists():
        gi.write_text("*\n!.gitignore\n", encoding="utf-8")
    return d


def cmd_ajouter(a, racine: Path) -> int:
    if a.type not in TYPES:
        raise SystemExit(f"type inconnu : {a.type} ({', '.join(sorted(TYPES))})")
    if a.youtube:
        script = Path(__file__).resolve().parent / "youtube.py"
        r = subprocess.run([sys.executable, str(script), "transcription", a.youtube], capture_output=True,
                           text=True, timeout=600)
        if r.returncode != 0 or len(r.stdout) < 200:
            r = subprocess.run([sys.executable, str(script), "analyser", a.youtube], capture_output=True,
                               text=True, timeout=900)
        texte = r.stdout
        if r.returncode != 0 or not texte.strip():
            raise SystemExit(f"vidéo illisible : {r.stderr.strip()[:200]}")
    else:
        texte = Path(a.fichier).read_text(encoding="utf-8", errors="ignore")
    index = lire_index(racine)
    mid = prochain_id(index)
    jour = a.date or dt.date.today().isoformat()
    brut = dossier_brut(racine) / f"{mid}-{jour}.txt"
    brut.write_text(texte, encoding="utf-8")
    index.append({"id": mid, "date": jour, "type": a.type, "sujet": a.sujet, "mots": len(texte.split()),
                  "fichier": str(brut.relative_to(racine)), "utilise_dans": ""})
    ecrire_index(racine, index)
    fiche = racine / "recherche" / "matiere" / f"{mid}.md"
    if not fiche.exists():
        fiche.write_text(
            f"# {mid} · {a.type} du {jour} · {a.sujet}\n\n"
            "À remplir par l'agent après lecture, sans aucun nom de personne ni donnée de contact :\n\n"
            "## Citations (sans nom : « le fondateur », « un client industriel »)\n\n"
            "## Chiffres et faits (source : ce document, date)\n\n"
            "## Objections et doutes entendus\n\n## Questions posées (FAQ, prompts IA à suivre)\n\n"
            "## Angles de contenu (avis tranché, histoire vécue, méthode)\n", encoding="utf-8")
    print(f"  {mid} ajoutée ({len(texte.split())} mots) ; brut hors dépôt, fiche à remplir : {fiche.relative_to(racine)}")
    return 0


def cmd_chercher(a, racine: Path) -> int:
    trouves = 0
    for r in lire_index(racine):
        for source in (racine / r["fichier"], racine / "recherche" / "matiere" / f"{r['id']}.md"):
            if not source.exists():
                continue
            for e in extraits(source.read_text(encoding="utf-8", errors="ignore"), a.motif, a.contexte)[:a.max]:
                trouves += 1
                print(f"  {r['id']} ({r['type']}, {r['date']}, {r['sujet'][:40]}) : {e[:300]}")
    print(f"  {trouves} passage(s).")
    return 0 if trouves else 1


def cmd_inutilisee(a, racine: Path) -> int:
    reste = [r for r in lire_index(racine) if not r.get("utilise_dans")]
    for r in reste:
        print(f"  {r['id']}  {r['date']}  {r['type']:<11} {r['mots']:>6} mots  {r['sujet']}")
    print(f"  {len(reste)} matière(s) pas encore utilisée(s).")
    return 0


def cmd_utilisee(a, racine: Path) -> int:
    index = lire_index(racine)
    for r in index:
        if r["id"] == a.id:
            pages = [p for p in r.get("utilise_dans", "").split(" | ") if p]
            r["utilise_dans"] = " | ".join(dict.fromkeys(pages + [a.page]))
            ecrire_index(racine, index)
            print(f"  {a.id} → {r['utilise_dans']}")
            return 0
    raise SystemExit(f"{a.id} introuvable")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    aj = sp.add_parser("ajouter")
    src = aj.add_mutually_exclusive_group(required=True)
    src.add_argument("--fichier")
    src.add_argument("--youtube")
    aj.add_argument("--type", default="appel")
    aj.add_argument("--sujet", required=True)
    aj.add_argument("--date", default="")
    ch = sp.add_parser("chercher")
    ch.add_argument("motif")
    ch.add_argument("--contexte", type=int, default=1)
    ch.add_argument("--max", type=int, default=5)
    sp.add_parser("inutilisee")
    ut = sp.add_parser("utilisee")
    ut.add_argument("--id", required=True)
    ut.add_argument("--page", required=True)
    a = p.parse_args(argv)
    racine = racine_projet()
    return {"ajouter": cmd_ajouter, "chercher": cmd_chercher, "inutilisee": cmd_inutilisee,
            "utilisee": cmd_utilisee}[a.cmd](a, racine)


if __name__ == "__main__":
    sys.exit(main())
