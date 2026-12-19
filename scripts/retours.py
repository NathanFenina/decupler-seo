#!/usr/bin/env python3
"""Journal des retours humains et réinjection dans les skills.

Une correction faite en conversation et qui n'est écrite nulle part sera répétée.
Ce script la consigne le jour même dans `memoire/retours.md`, puis la réinjecte dans
le skill qu'elle concerne, dans une section « Règles apprises » datée :

- skill `projet-*` (règle propre au client) : écrit directement dans
  `.claude/skills/<skill>/SKILL.md` du projet ;
- skill de méthode (`seo-*`, `geo-*`) : jamais modifié dans un projet (la synchro
  l'écraserait) ; la règle part dans `memoire/a-remonter.md` et se remonte par
  `projet.py remonter`. Dans le dépôt decupler-seo lui-même, elle s'écrit dans
  `skills/<skill>/SKILL.md`.

    python3 retours.py ajouter --retour "arrête les phrases « C'est là que »" \\
        --regle "Pas de transition « C'est là que » : dire où et quoi directement" \\
        --skill projet-ecriture-naturelle --portee client
    python3 retours.py injecter --tout
    python3 retours.py a-reinjecter [--json]
    python3 retours.py repetes [--ecrire]      # un retour vu deux fois devient une règle
    python3 retours.py ecarts --avant brouillon.md --apres publie.html --page /guide-x/

`ecarts` compare la version livrée et celle que l'humain a gardée (publiée, relue, suggestions
acceptées) : phrases supprimées, réécrites, ajoutées, dans `memoire/ecarts/`. On apprend ainsi
de chaque correction sans demander à l'humain de l'expliquer ; un écart qui revient devient une
règle par `ajouter`.

`repetes` lit `memoire/retours.md`, les corrections de `journal/relectures.csv` et la
colonne « Règle » de `memoire/carnet-redaction.md` : une même règle vue deux fois est
proposée (ou écrite avec --ecrire) comme règle du skill, pour ne plus être redemandée.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import racine_projet  # noqa: E402

ENTETE = """# Retours humains

Chaque correction faite en conversation, écrite le jour même (règle commune 19). Une
ligne « à réinjecter » passe dans le skill visé (`retours.py injecter`) ; portée
« tous » : elle part aussi dans `memoire/a-remonter.md`.

| Date | Retour (mots de l'humain) | Règle | Portée | Skill visé | Statut |
|---|---|---|---|---|---|
"""
SECTION = "## Règles apprises"
INTRO_SECTION = ("Règles nées des retours humains, des relectures et des mesures à J+28, datées. "
                 "Elles priment sur le reste du skill quand elles le contredisent.")
LIGNES_SKILL_MAX = 480
MOTS_VIDES = {"les", "des", "une", "dans", "pour", "avec", "sans", "jamais", "toujours", "plus",
              "pas", "que", "qui", "est", "sur", "par", "aux", "son", "ses", "leur", "cette", "elle"}


# ─── Fichiers ─────────────────────────────────────────────────────

def chemin_retours() -> Path:
    return racine_projet() / "memoire" / "retours.md"


def lire_tableau(chemin: Path) -> list[list[str]]:
    if not chemin.is_file():
        return []
    lignes = []
    for l in chemin.read_text(encoding="utf-8").splitlines():
        if not l.startswith("|") or set(l.replace("|", "").strip()) <= {"-", " "}:
            continue
        cellules = [c.strip() for c in l.strip().strip("|").split("|")]
        if cellules and cellules[0].lower() == "date":
            continue
        lignes.append(cellules)
    return lignes


def lire_retours() -> list[dict]:
    cles = ["date", "retour", "regle", "portee", "skill", "statut"]
    return [dict(zip(cles, c + [""] * (6 - len(c)))) for c in lire_tableau(chemin_retours())]


def ecrire_retours(retours: list[dict]) -> None:
    f = chemin_retours()
    f.parent.mkdir(parents=True, exist_ok=True)
    texte = f.read_text(encoding="utf-8") if f.is_file() else ENTETE
    avant = texte.split("| Date |")[0] if "| Date |" in texte else ENTETE.split("| Date |")[0]
    corps = "\n".join("| " + " | ".join(r[k].replace("|", "/") for k in
                                         ("date", "retour", "regle", "portee", "skill", "statut")) + " |"
                      for r in retours)
    f.write_text(avant + "| Date | Retour (mots de l'humain) | Règle | Portée | Skill visé | Statut |\n"
                 "|---|---|---|---|---|---|\n" + corps + ("\n" if corps else ""), encoding="utf-8")


def dossier_skill(skill: str) -> tuple[Path | None, bool]:
    """(chemin du SKILL.md, modifiable ici ?)."""
    racine = racine_projet()
    for base in (racine / ".claude" / "skills", racine / "skills"):
        f = base / skill / "SKILL.md"
        if f.is_file():
            methode = not skill.startswith("projet-")
            dans_le_depot_methode = base == racine / "skills" and (racine / ".claude-plugin").is_dir()
            return f, (not methode) or dans_le_depot_methode
    return None, False


def ajouter_a_remonter(date: str, regle: str, origine: str) -> None:
    f = racine_projet() / "memoire" / "a-remonter.md"
    if not f.is_file():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("# À remonter : ce que ce projet a appris et qui vaut pour tous\n\n"
                     "Lu par la routine de master le vendredi. Une ligne par règle, sans nom de client "
                     "ni chiffre.\n\n| Date | Règle ou amélioration | Origine | Statut |\n|---|---|---|---|\n",
                     encoding="utf-8")
    if regle in f.read_text(encoding="utf-8"):
        return
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(f"| {date} | {regle} | {origine} | à remonter |\n")


# ─── Réinjection dans un skill ───────────────────────────────────

def injecter_regle(skill: str, regle: str, origine: str, date: str | None = None,
                   cle: str | None = None) -> str:
    """Écrit la règle datée dans la section « Règles apprises » du skill.

    `cle` (facultatif) identifie une règle qu'on remplace au lieu d'empiler (ex. la
    conclusion d'une mesure J+28 sur un type de modification). Renvoie le statut.
    """
    date = date or dt.date.today().isoformat()
    f, modifiable = dossier_skill(skill)
    if f is None and not skill.startswith(("seo-", "geo-")):
        return f"à réinjecter (skill {skill} introuvable : le créer ou viser un autre skill)"
    if not modifiable:
        ajouter_a_remonter(date, regle, f"{origine} (skill de méthode {skill})")
        return f"à remonter ({skill} est un skill de méthode : projet.py remonter)"
    marque = f"[{cle}] " if cle else ""
    ligne = f"- {date} · {marque}{regle} ({origine})"
    texte = f.read_text(encoding="utf-8")
    cible, ref = f, None
    if texte.count("\n") >= LIGNES_SKILL_MAX and SECTION not in texte:
        ref = f.parent / "references" / "regles-apprises.md"
        if not ref.is_file():
            ref.parent.mkdir(parents=True, exist_ok=True)
            ref.write_text(f"# Règles apprises\n\n{INTRO_SECTION}\n\n", encoding="utf-8")
        texte = texte.rstrip() + f"\n\n{SECTION}\n\n{INTRO_SECTION} Liste : `references/regles-apprises.md`.\n"
        f.write_text(texte, encoding="utf-8")
    if "references/regles-apprises.md" in texte and (f.parent / "references" / "regles-apprises.md").is_file():
        cible = f.parent / "references" / "regles-apprises.md"
        texte = cible.read_text(encoding="utf-8")
    if regle in texte:
        return f"déjà dans {skill}"
    lignes = texte.rstrip("\n").split("\n")
    if cle and any(f"[{cle}]" in l for l in lignes):
        lignes = [ligne if f"[{cle}]" in l else l for l in lignes]
        cible.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        return f"dans {skill}"
    if cible == f and SECTION not in texte:
        lignes += ["", SECTION, "", INTRO_SECTION, ""]
    if cible == f:
        i = lignes.index(SECTION)
        j = i + 1
        while j < len(lignes) and not lignes[j].startswith("## "):
            j += 1
        while j > i + 1 and not lignes[j - 1].strip():
            j -= 1
        if lignes[j - 1].strip() == INTRO_SECTION:
            lignes.insert(j, "")
            j += 1
        lignes.insert(j, ligne)
    else:
        lignes.append(ligne)
    cible.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return f"dans {skill}"


# ─── Commandes ────────────────────────────────────────────────────

def cmd_ajouter(a) -> int:
    date = a.date or dt.date.today().isoformat()
    retours = lire_retours()
    retours.append({"date": date, "retour": a.retour.strip(), "regle": a.regle.strip(),
                    "portee": a.portee, "skill": a.skill, "statut": "à réinjecter"})
    ecrire_retours(retours)
    if a.portee == "tous":
        ajouter_a_remonter(date, a.regle.strip(), "retour humain")
    print(f"  Retour consigné dans memoire/retours.md ({a.skill}, portée {a.portee}).")
    if a.injecter:
        return cmd_injecter(argparse.Namespace(tout=True, ligne=None))
    print("  Réinjecter : python3 .claude/decupler-seo/scripts/retours.py injecter --tout")
    return 0


def cmd_injecter(a) -> int:
    retours = lire_retours()
    n = 0
    for i, r in enumerate(retours, 1):
        if a.ligne and i != a.ligne:
            continue
        if not r["statut"].startswith("à réinjecter") or not r["skill"]:
            continue
        r["statut"] = injecter_regle(r["skill"], r["regle"], f"retour du {r['date']}", r["date"])
        print(f"  · ligne {i} → {r['statut']}")
        n += 1
    ecrire_retours(retours)
    print(f"  {n} retour(s) traité(s).")
    return 0


def cmd_a_reinjecter(a) -> int:
    attente = [r for r in lire_retours() if not r["statut"].startswith(("dans ", "déjà dans", "remontée", "fusionnée"))]
    if a.json:
        print(json.dumps(attente, ensure_ascii=False, indent=1))
        return 0
    if not attente:
        print("  Aucun retour en attente : tous sont dans un skill.")
        return 0
    print(f"  {len(attente)} retour(s) pas encore dans un skill :")
    for r in attente:
        print(f"   · {r['date']} {r['regle']} → {r['skill']} ({r['statut']})")
    return 0


def mots(texte: str) -> set[str]:
    t = unicodedata.normalize("NFKD", texte.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return {m for m in re.findall(r"[a-z0-9]{3,}", t) if m not in MOTS_VIDES}


def semblables(a: str, b: str, seuil: float = 0.5) -> bool:
    x, y = mots(a), mots(b)
    if not x or not y:
        return False
    return len(x & y) / len(x | y) >= seuil


def occurrences() -> list[dict]:
    """Toutes les règles et corrections connues : retours, relectures, carnet."""
    occ = [{"texte": r["regle"] or r["retour"], "source": f"retour du {r['date']}", "skill": r["skill"],
            "date": r["date"], "dans_un_skill": r["statut"].startswith(("dans ", "déjà dans"))}
           for r in lire_retours()]
    rel = racine_projet() / "journal" / "relectures.csv"
    if rel.is_file():
        with open(rel, newline="", encoding="utf-8") as fh:
            for l in csv.DictReader(fh):
                for c in filter(None, (x.strip() for x in (l.get("corrections") or "").split("|"))):
                    occ.append({"texte": c, "source": f"relecture {l['page']}", "skill": "",
                                "date": l["date"], "dans_un_skill": False})
    carnet = racine_projet() / "memoire" / "carnet-redaction.md"
    for c in lire_tableau(carnet):
        if len(c) >= 4 and c[3]:
            occ.append({"texte": c[3], "source": f"carnet ({c[0]})", "skill": "", "date": c[0],
                        "dans_un_skill": bool(re.search(r"projet-|seo-|geo-", c[4] if len(c) > 4 else ""))})
    return occ


def groupes_repetes() -> list[list[dict]]:
    occ = occurrences()
    groupes: list[list[dict]] = []
    for o in occ:
        for g in groupes:
            if semblables(o["texte"], g[0]["texte"]):
                g.append(o)
                break
        else:
            groupes.append([o])
    # Deux sources distinctes (deux pages, deux retours) : le même défaut relevé à deux tours
    # de relecture d'une même page n'est pas encore une règle, c'est une correction pas faite.
    return [g for g in groupes if len({o["source"] for o in g}) >= 2 and not any(o["dans_un_skill"] for o in g)]


def cmd_repetes(a) -> int:
    groupes = groupes_repetes()
    if not groupes:
        print("  Aucun retour vu deux fois qui ne soit pas déjà une règle de skill.")
        return 0
    print(f"  {len(groupes)} retour(s) vu(s) au moins deux fois : à écrire comme règle, pour ne plus le redemander.")
    for g in groupes:
        skill = next((o["skill"] for o in g if o["skill"]), a.skill)
        sources = sorted({o["source"] for o in g})
        print(f"   · « {g[0]['texte']} » ({len(sources)} fois : {', '.join(sources)}) → {skill}")
        if a.ecrire:
            statut = injecter_regle(skill, g[0]["texte"], f"vu {len(sources)} fois")
            print(f"     {statut}")
    return 0


# ─── Écarts : ce que l'humain a changé dans notre texte ───────────

def phrases(texte: str) -> list[str]:
    """Texte (Markdown ou HTML) découpé en phrases, balises retirées."""
    import html as _html
    brut = re.sub(r"<[^>]+>", " ", texte or "")
    brut = _html.unescape(re.sub(r"[#*_>`|]+", " ", brut))
    morceaux = re.split(r"(?<=[.!?…])\s+|\n{2,}", brut)
    return [re.sub(r"\s+", " ", m).strip() for m in morceaux if len(m.strip()) > 2]


def ecarts(avant: str, apres: str) -> dict:
    """Phrases supprimées, ajoutées et réécrites entre notre version et celle que l'humain a gardée."""
    import difflib
    a, b = phrases(avant), phrases(apres)
    sortie = {"supprimees": [], "ajoutees": [], "reecrites": []}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op == "delete":
            sortie["supprimees"] += a[i1:i2]
        elif op == "insert":
            sortie["ajoutees"] += b[j1:j2]
        elif op == "replace":
            for x, y in zip(a[i1:i2], b[j1:j2]):
                sortie["reecrites"].append((x, y))
            sortie["supprimees"] += a[i1 + (j2 - j1):i2]
            sortie["ajoutees"] += b[j1 + (i2 - i1):j2]
    return sortie


def cmd_ecarts(a) -> int:
    avant = Path(a.avant).read_text(encoding="utf-8")
    apres = Path(a.apres).read_text(encoding="utf-8")
    e = ecarts(avant, apres)
    total = len(phrases(avant)) or 1
    touchees = len(e["supprimees"]) + len(e["reecrites"])
    jour = dt.date.today().isoformat()
    slug = re.sub(r"[^a-z0-9]+", "-", (a.page or Path(a.apres).stem).lower()).strip("-")[:60]
    md = [f"# Écarts relevés le {jour} : {a.page or slug}", "",
          f"{touchees} phrase(s) sur {total} supprimée(s) ou réécrite(s) ({round(100 * touchees / total)} %), "
          f"{len(e['ajoutees'])} ajoutée(s).", "",
          "Pour chaque écart qui se répète : `retours.py ajouter --retour \"<l'écart>\" --regle \"<la règle>\" "
          "--skill <skill>`.", "", "## Réécrites (notre version → la leur)", ""]
    md += [f"- « {x} »\n  → « {y} »" for x, y in e["reecrites"]] or ["- aucune"]
    md += ["", "## Supprimées", ""] + ([f"- « {x} »" for x in e["supprimees"]] or ["- aucune"])
    md += ["", "## Ajoutées par l'humain", ""] + ([f"- « {x} »" for x in e["ajoutees"]] or ["- aucune"])
    sortie = racine_projet() / "memoire" / "ecarts" / f"{jour}-{slug}.md"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"  {touchees}/{total} phrases touchées, {len(e['ajoutees'])} ajoutées → {sortie}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Journal des retours humains et réinjection dans les skills")
    sp = p.add_subparsers(dest="commande", required=True)
    aj = sp.add_parser("ajouter")
    aj.add_argument("--retour", required=True, help="les mots de l'humain, tels quels")
    aj.add_argument("--regle", required=True, help="la règle qu'on en tire, applicable seule")
    aj.add_argument("--skill", required=True, help="skill visé : projet-… (client) ou seo-…/geo-… (méthode)")
    aj.add_argument("--portee", choices=["client", "tous"], default="client")
    aj.add_argument("--date")
    aj.add_argument("--injecter", action="store_true", help="réinjecter tout de suite")
    inj = sp.add_parser("injecter")
    inj.add_argument("--tout", action="store_true")
    inj.add_argument("--ligne", type=int)
    ar = sp.add_parser("a-reinjecter")
    ar.add_argument("--json", action="store_true")
    rp = sp.add_parser("repetes")
    rp.add_argument("--ecrire", action="store_true")
    rp.add_argument("--skill", default="projet-marque", help="skill par défaut quand aucun n'est indiqué")
    ec = sp.add_parser("ecarts", help="ce que l'humain a changé entre notre version et la sienne")
    ec.add_argument("--avant", required=True, help="notre version (brouillon livré)")
    ec.add_argument("--apres", required=True, help="la version gardée (publiée, relue, suggestions acceptées)")
    ec.add_argument("--page", default="")
    a = p.parse_args()
    return {"ajouter": cmd_ajouter, "injecter": cmd_injecter, "a-reinjecter": cmd_a_reinjecter,
            "repetes": cmd_repetes, "ecarts": cmd_ecarts}[a.commande](a)


if __name__ == "__main__":
    sys.exit(main())
