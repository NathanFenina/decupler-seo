#!/usr/bin/env python3
"""Étude originale : ce que les IA recommandent sur une catégorie, et ce qu'elles lisent pour le faire.

Le relevé des prompts (`share_of_model.py` ou `suivi.py prompts`) garde, réponse par réponse, les marques
nommées, les pages lues et les sous-recherches lancées par le moteur (fan-out). Ce script en tire les tableaux
d'une étude publiable : marques nommées contre sites lus, domaines les plus lus par type, pages lues par
réponse, thèmes des sous-recherches, sources lues mais jamais nommées.

    python3 etude.py --releve donnees/suivi-prompts.csv --marques recherche/etude/marques.csv \
        [--mois AAAA-MM] [--titre "Logiciels B2B"] [--sortie rapports/etude-AAAA-MM-JJ.md]

`marques.csv` : colonnes `nom,domaine` (une ligne par marque de la catégorie, par exemple
`HubSpot,hubspot.com`). Une marque est « nommée » quand son nom apparaît dans `concurrents_nommes`
(relevé lancé avec `--concurrents` = la liste des marques) ; son site est « lu » quand une page lue ou une
source de la réponse est sur son domaine.

Le script ne pose aucune question aux IA et n'invente rien : il compte ce que le relevé contient. Les limites
(échantillon, date unique, réponses non déterministes) sont écrites en tête du rapport. Sans dépendance.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hors_site import type_source  # noqa: E402

THEMES = {
    "prix": r"\b(prix|tarifs?|pricing|price|co[uû]t|combien|officiel|official)\b",
    "conformité": r"\b(rgpd|gdpr|h[ée]bergement|hosting|eidas|anssi|facture [ée]lectronique|e-invoicing|"
                  r"plateformes? agr[ée][ée]es?|pdp|conformit[ée]|certifi[ée]|souverain)",
    "avis": r"\b(avis|reviews?|g2|capterra|trustpilot|appvizer)\b",
    "comparatif": r"\b(comparatif|comparaison|vs|versus|meilleurs?|best|top|alternatives?|classement)\b",
}


# ─── Fonctions pures (testées) ────────────────────────────────────

def domaine(url: str) -> str:
    d = urllib.parse.urlparse(url if "//" in url else "https://" + url).netloc.lower()
    return d.removeprefix("www.")


def sur_domaine(dom: str, cible: str) -> bool:
    return bool(cible) and (dom == cible or dom.endswith("." + cible))


def liste(valeur: str, sep: str) -> list[str]:
    return [x.strip() for x in str(valeur or "").split(sep) if x.strip()]


def pages_lues(r: dict) -> list[str]:
    return liste(r.get("pages", ""), "|")


def domaines_lus(r: dict) -> set[str]:
    doms = {domaine(u) for u in pages_lues(r)}
    doms |= {d.lower().removeprefix("www.") for d in liste(r.get("sources", ""), ",")}
    return {d for d in doms if d}


def requetes(r: dict) -> list[str]:
    return liste(r.get("requetes_web") or r.get("requetes", ""), "|")


def marques_vs_lectures(lignes: list[dict], marques: list[dict]) -> list[dict]:
    """Pour chaque marque : réponses qui la nomment, réponses qui lisent son site, et les deux à la fois."""
    out = []
    for m in marques:
        nom, dom = m["nom"], m.get("domaine", "").lower().removeprefix("www.")
        nommee = lue = les_deux = 0
        for r in lignes:
            n = nom.lower() in [c.lower() for c in liste(r.get("concurrents_nommes", ""), ",")]
            l = any(sur_domaine(d, dom) for d in domaines_lus(r))
            nommee += n
            lue += l
            les_deux += n and l
        out.append({"marque": nom, "domaine": dom, "nommee": nommee, "site_lu": lue, "nommee_et_lue": les_deux})
    return sorted(out, key=lambda x: (-x["nommee"], -x["site_lu"], x["marque"]))


def domaines_les_plus_lus(lignes: list[dict], marques: list[dict], n: int = 20) -> list[dict]:
    """Les domaines lus dans le plus de réponses, avec leur type de source."""
    compte = Counter()
    for r in lignes:
        compte.update(domaines_lus(r))
    doms_marques = {m.get("domaine", "").lower(): m["nom"] for m in marques}
    out = []
    for d, c in compte.most_common(n):
        marque = next((nom for dm, nom in doms_marques.items() if sur_domaine(d, dm)), "")
        out.append({"domaine": d, "reponses": c, "type": "éditeur" if marque else type_source(d),
                    "marque": marque})
    return out


def pages_par_reponse(lignes: list[dict]) -> float:
    avec = [len(pages_lues(r)) for r in lignes]
    return round(sum(avec) / len(avec), 1) if avec else 0.0


def themes_requetes(lignes: list[dict], marques: list[dict]) -> dict:
    """Part des réponses dont les sous-recherches touchent chaque thème ; « nominatif » = au moins deux
    marques dans une même sous-recherche."""
    noms = [m["nom"].lower() for m in marques]
    avec_requetes = [r for r in lignes if requetes(r)]
    res = {t: 0 for t in THEMES} | {"nominatif": 0}
    for r in avec_requetes:
        qs = [q.lower() for q in requetes(r)]
        for t, motif in THEMES.items():
            res[t] += any(re.search(motif, q) for q in qs)
        res["nominatif"] += any(sum(n in q for n in noms) >= 2 for q in qs)
    res["reponses_avec_requetes"] = len(avec_requetes)
    return res


def requetes_par_categorie(lignes: list[dict], n: int = 5) -> dict[str, list[str]]:
    par = defaultdict(list)
    for r in lignes:
        cat = r.get("silo") or r.get("prompt", "")[:60]
        for q in requetes(r):
            if q not in par[cat]:
                par[cat].append(q)
    return {c: qs[:n] for c, qs in par.items()}


def lues_jamais_nommees(tableau: list[dict]) -> list[dict]:
    """Le piège : un site lu par les IA, sans que sa marque soit nommée."""
    return [m for m in tableau if m["site_lu"] and not m["nommee"]]


def nommees_jamais_lues(tableau: list[dict]) -> list[dict]:
    return [m for m in tableau if m["nommee"] and not m["site_lu"]]


def rapport(lignes: list[dict], marques: list[dict], titre: str, date: str) -> str:
    moteurs = sorted({r.get("moteur", "") for r in lignes if r.get("moteur")})
    prompts = sorted({r.get("prompt", "") for r in lignes if r.get("prompt")})
    tab = marques_vs_lectures(lignes, marques)
    th = themes_requetes(lignes, marques)
    o = [f"# Étude : {titre}", "",
         f"Relevé du {date} : {len(prompts)} questions, {len(moteurs)} moteurs ({', '.join(moteurs)}), "
         f"{len(lignes)} réponses, recherche web activée.", "",
         "**Limites** : un échantillon, une date ; les réponses des IA varient d'une fois à l'autre. "
         "Les chiffres décrivent ce relevé, pas le marché entier. Les moteurs qui ne donnent que des "
         "redirections (Gemini) n'ont pas de pages lues exactes.", "",
         f"## Chiffres clés", "",
         f"- Pages lues par réponse : {pages_par_reponse(lignes)} en moyenne.",
         f"- Marques nommées sans que leur site soit lu dans la même réponse : "
         f"{sum(m['nommee'] - m['nommee_et_lue'] for m in tab)} mentions sur {sum(m['nommee'] for m in tab)}.",
         ""]
    o += ["## Marques nommées et sites lus", "", "| Marque | Nommée (réponses) | Site lu (réponses) | Les deux |",
          "|---|---|---|---|"]
    o += [f"| {m['marque']} | {m['nommee']} | {m['site_lu']} | {m['nommee_et_lue']} |" for m in tab if m["nommee"] or m["site_lu"]]
    o += ["", "## Domaines les plus lus", "", "| Domaine | Réponses | Type |", "|---|---|---|"]
    o += [f"| {d['domaine']} | {d['reponses']} | {d['type']}{' (' + d['marque'] + ')' if d['marque'] else ''} |"
          for d in domaines_les_plus_lus(lignes, marques)]
    n = th.pop("reponses_avec_requetes")
    o += ["", f"## Thèmes des sous-recherches ({n} réponses avec sous-recherches visibles)", "",
          "| Thème | Réponses |", "|---|---|"]
    o += [f"| {t} | {c} |" for t, c in th.items()]
    o += ["", "## Sous-recherches par catégorie (5 premières)", ""]
    for cat, qs in requetes_par_categorie(lignes).items():
        o.append(f"- **{cat}** : " + " ; ".join(f"« {q} »" for q in qs))
    piege = lues_jamais_nommees(tab)
    if piege:
        o += ["", "## Lues mais jamais nommées", ""]
        o += [f"- {m['marque']} : site lu dans {m['site_lu']} réponses, nommée dans aucune." for m in piege]
    o += ["", "## À reprendre", "",
          "Chaque chiffre publié va dans `memoire/faits.md` avec la source « relevé du " + date + " » avant "
          "d'entrer dans une page. Le protocole (questions, moteurs, date) est publié avec l'étude."]
    return "\n".join(o) + "\n"


# ─── Entrée ───────────────────────────────────────────────────────

def lire_csv(chemin: Path) -> list[dict]:
    with chemin.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--releve", required=True, help="CSV du relevé (suivi-prompts.csv ou sortie de share_of_model)")
    p.add_argument("--marques", required=True, help="CSV nom,domaine des marques de la catégorie")
    p.add_argument("--mois", default="", help="ne garder que ce mois (AAAA-MM)")
    p.add_argument("--titre", default="ce que les IA recommandent")
    p.add_argument("--sortie", default="")
    a = p.parse_args(argv)
    lignes = lire_csv(Path(a.releve))
    if a.mois:
        lignes = [r for r in lignes if r.get("mois") == a.mois]
    lignes = [r for r in lignes if r.get("famille", "") != "marque"]
    if not lignes:
        print("Aucune réponse dans le relevé pour ce filtre.", file=sys.stderr)
        return 1
    marques = [m for m in lire_csv(Path(a.marques)) if m.get("nom")]
    date = max((r.get("date", "") for r in lignes), default="") or dt.date.today().isoformat()
    texte = rapport(lignes, marques, a.titre, date)
    sortie = Path(a.sortie or f"rapports/etude-{dt.date.today().isoformat()}.md")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(texte, encoding="utf-8")
    print(f"✅ {sortie} ({len(lignes)} réponses, {len(marques)} marques)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
