#!/usr/bin/env python3
"""Carte des skills : quand s'en servir, frontières, qui s'en sert, doublons, skills inutilisés.

    python3 carte_skills.py                       # écrit docs/CARTE-SKILLS.md (méthode)
    python3 carte_skills.py --verifier            # code 1 si la carte n'est plus à jour
    python3 carte_skills.py --projet <dossier>    # carte d'un projet : méthode + skills projet

Pour chaque skill : la première phrase de sa description (quand s'en servir), sa
frontière « Pas pour … → autre skill », et le nombre de SOP, commandes, agents et
autres skills qui le citent. Puis deux listes à traiter :

- **doublons possibles** : deux skills dont les descriptions se ressemblent, sans
  frontière écrite entre eux (à départager par un « Pas pour … » ou à fusionner) ;
- **skills inutilisés** : cités par aucune SOP, commande, agent ni autre skill (à
  relier dans une SOP, ou à retirer s'ils ne servent pas).

Avec --projet, les skills du projet (hors méthode) sont comparés à ceux de la méthode :
un skill projet qui refait un skill de méthode est signalé (il doit seulement ajouter
le propre au client et renvoyer au skill de méthode).
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "docs" / "CARTE-SKILLS.md"
SEUIL_RESSEMBLANCE = 0.30
SEUIL_PROJET = 0.12   # un skill projet face au skill de méthode le plus proche
MOTS_VIDES = set("""les des une dans pour avec sans par sur aux est que qui son ses leur cette
quand chaque tout tous page pages site sites skill declencher fait faire avant apres plus
""".split())


def lire_skill(f: Path) -> dict:
    texte = f.read_text(encoding="utf-8", errors="ignore")
    m = re.match(r"---\n(.*?)\n---", texte, re.S)
    bloc = m.group(1) if m else ""
    d = re.search(r"^description:\s*(.*?)(?=\n[A-Za-z_-]+:|\Z)", bloc, re.S | re.M)
    desc = " ".join((d.group(1) if d else "").split()).lstrip(">|- ").strip().strip('"')
    pas_pour = re.findall(r"Pas pour ([^.]*?)(?:→|->)\s*`?([a-z0-9-]+)`?", desc + " " + texte[:4000])
    premiere = re.split(r"(?<=[.!?])\s", desc, maxsplit=1)[0]
    return {"nom": f.parent.name, "desc": desc, "quand": premiere, "frontieres": pas_pour,
            "regles_apprises": "## Règles apprises" in texte}


def mots(texte: str) -> set[str]:
    t = unicodedata.normalize("NFKD", texte.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return {m for m in re.findall(r"[a-z]{4,}", t) if m not in MOTS_VIDES}


def ressemblance(a: str, b: str) -> float:
    x, y = mots(a), mots(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def familles() -> dict[str, str]:
    """Famille de chaque skill, lue dans docs/SKILLS.md (titres de section)."""
    res, famille = {}, "Autres"
    f = RACINE / "docs" / "SKILLS.md"
    if f.is_file():
        for l in f.read_text(encoding="utf-8").splitlines():
            if l.startswith("## "):
                famille = l[3:].strip()
            for nom in re.findall(r"^\|\s*`([a-z0-9-]+)`", l):
                res[nom] = famille
    return res


def citations(nom: str, textes: dict[str, str]) -> dict[str, int]:
    motif = re.compile(rf"(?<![a-z0-9-]){re.escape(nom)}(?![a-z0-9-])")
    compte = {"sop": 0, "commandes": 0, "agents": 0, "skills": 0}
    for chemin, texte in textes.items():
        if chemin.endswith(f"/{nom}/SKILL.md") or not motif.search(texte):
            continue
        cle = ("sop" if "/sop/" in chemin else "commandes" if chemin.startswith("commands/")
               else "agents" if chemin.startswith("agents/") else "skills" if chemin.startswith("skills/") else None)
        if cle:
            compte[cle] += 1
    return compte


def textes_methode() -> dict[str, str]:
    res = {}
    for motif in ("docs/sop/*.md", "commands/*.md", "agents/*.md", "skills/*/SKILL.md", "skills/*/references/*.md"):
        for f in RACINE.glob(motif):
            res[str(f.relative_to(RACINE))] = f.read_text(encoding="utf-8", errors="ignore")
    return res


def doublons(skills: list[dict]) -> list[tuple[str, str, float]]:
    res = []
    for i, a in enumerate(skills):
        for b in skills[i + 1:]:
            r = ressemblance(a["desc"], b["desc"])
            relies = any(c == b["nom"] for _, c in a["frontieres"]) or any(c == a["nom"] for _, c in b["frontieres"])
            if r >= SEUIL_RESSEMBLANCE and not relies:
                res.append((a["nom"], b["nom"], r))
    return sorted(res, key=lambda x: -x[2])


def carte_methode() -> str:
    skills = [lire_skill(f) for f in sorted((RACINE / "skills").glob("*/SKILL.md"))]
    fam = familles()
    textes = textes_methode()
    lignes = ["# Carte des skills", "",
              "Générée par `scripts/carte_skills.py` : ne pas éditer à la main (le test",
              "`test_carte_skills.py` vérifie qu'elle est à jour). Une ligne par skill : quand",
              "s'en servir, sa frontière avec le skill voisin, et qui le cite (SOP, commandes,",
              "agents, autres skills). Pour un projet : `carte_skills.py --projet <dossier>`.", ""]
    par_famille: dict[str, list[dict]] = {}
    for s in skills:
        par_famille.setdefault(fam.get(s["nom"], "Autres"), []).append(s)
    inutilises = []
    for famille, liste in par_famille.items():
        lignes += [f"## {famille}", "", "| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |",
                   "|---|---|---|---|"]
        for s in liste:
            c = citations(s["nom"], textes)
            if not any(c.values()):
                inutilises.append(s["nom"])
            front = " ; ".join(f"{q.strip()} → `{n}`" for q, n in s["frontieres"][:2]) or "—"
            lignes.append(f"| `{s['nom']}` | {s['quand'].replace('|', '/')} | {front.replace('|', '/')} | "
                          f"{c['sop']} · {c['commandes']} · {c['agents']} · {c['skills']} |")
        lignes.append("")
    lignes += ["## À traiter", "", "### Doublons possibles (descriptions proches, sans frontière écrite)", ""]
    lignes += [f"- `{a}` et `{b}` (ressemblance {r:.2f}) : ajouter un « Pas pour … → » à l'un des deux, "
               "ou les fusionner" for a, b, r in doublons(skills)] or ["_(aucun)_"]
    lignes += ["", "### Skills cités nulle part", ""]
    lignes += [f"- `{n}` : le relier dans une SOP ou une commande, ou le retirer s'il ne sert pas"
               for n in inutilises] or ["_(aucun)_"]
    sans = [s["nom"] for s in skills if not s["frontieres"]]
    lignes += ["", "### Sans frontière « Pas pour … »", "",
               f"{len(sans)} skill(s) : " + (", ".join(f"`{n}`" for n in sans) if sans else "_(aucun)_"), ""]
    return "\n".join(lignes)


def carte_projet(dossier: Path) -> str:
    base = dossier / ".claude" / "skills"
    source = RACINE / "skills" if (RACINE / "skills").is_dir() else base
    methode = {f.parent.name: lire_skill(f) for f in source.glob("*/SKILL.md")
               if f.parent.name.startswith(("seo-", "geo-"))}
    propres = [lire_skill(f) for f in sorted(base.glob("*/SKILL.md")) if f.parent.name not in methode]
    lignes = [f"# Carte des skills du projet {dossier.name}", "",
              f"{len(methode)} skills de méthode (voir `docs/CARTE-SKILLS.md` de decupler-seo) et "
              f"{len(propres)} skills propres au projet.", "",
              "| Skill projet | Quand s'en servir | Frontière | Règles apprises | Proche d'un skill de méthode |",
              "|---|---|---|---|---|"]
    agents_dir = RACINE / "agents" if (RACINE / "agents").is_dir() else dossier / ".claude" / "agents"
    agents = [f.stem for f in agents_dir.glob("seo-*.md")]
    for s in propres:
        proche = max(((n, ressemblance(s["desc"], m["desc"])) for n, m in methode.items()), key=lambda x: x[1])
        racines = {m[:6] for m in s["nom"].split("-")[1:] if len(m) >= 6}
        par_nom = [n for n in list(methode) + agents if racines & {m[:6] for m in n.split("-")[1:] if len(m) >= 6}]
        if par_nom:
            proche = (par_nom[0], max(proche[1], SEUIL_PROJET))
        texte_skill = (dossier / ".claude" / "skills" / s["nom"] / "SKILL.md").read_text(encoding="utf-8", errors="ignore")
        renvoi = proche[0] in texte_skill
        alerte = f"`{proche[0]}` ({proche[1]:.2f})"
        client = dossier.name.replace("-", "")
        propre = s["nom"].startswith("projet-") or client[:6] in s["nom"].replace("-", "")
        if not propre:
            alerte = "skill tiers (design, front) : hors carte de méthode"
        elif proche[1] >= SEUIL_PROJET:
            alerte += " : renvoie bien vers lui" if renvoi else " : refait-il ce skill ? n'y renvoie pas"
        front = " ; ".join(f"→ `{n}`" for _, n in s["frontieres"][:2]) or "—"
        lignes.append(f"| `{s['nom']}` | {s['quand'][:140].replace('|', '/')} | {front} | "
                      f"{'oui' if s['regles_apprises'] else 'non'} | {alerte} |")
    flous = [s["nom"] for s in propres if "Déclencher" not in s["desc"] and "Use when" not in s["desc"]
             and "Use this" not in s["desc"]]
    lignes += ["", "Descriptions qui ne disent pas quand se déclencher : " +
               (", ".join(f"`{n}`" for n in flous) if flous else "_(aucune)_"), ""]
    lignes += ["Doublons entre skills du projet : " +
               (", ".join(f"`{a}` / `{b}`" for a, b, _ in doublons(propres)) or "_(aucun)_"), ""]
    return "\n".join(lignes)


def main() -> int:
    p = argparse.ArgumentParser(description="Carte des skills")
    p.add_argument("--verifier", action="store_true")
    p.add_argument("--projet")
    p.add_argument("--sortie")
    a = p.parse_args()
    if a.projet:
        texte = carte_projet(Path(a.projet).expanduser().resolve())
        if a.sortie:
            Path(a.sortie).write_text(texte, encoding="utf-8")
        else:
            print(texte)
        return 0
    texte = carte_methode()
    if a.verifier:
        actuel = SORTIE.read_text(encoding="utf-8") if SORTIE.is_file() else ""
        if actuel.strip() != texte.strip():
            print("  docs/CARTE-SKILLS.md n'est plus à jour : python3 scripts/carte_skills.py")
            return 1
        print("  Carte des skills à jour.")
        return 0
    SORTIE.write_text(texte, encoding="utf-8")
    print(f"  {SORTIE.relative_to(RACINE)} écrite.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
