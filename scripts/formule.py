#!/usr/bin/env python3
"""Formule vendue au client (ex. « performance ») : réglages, gestes de la semaine, compteur du mois.

    python3 formule.py etat [--json]                      formule active ? réglages lus dans la config
    python3 formule.py plan [--date J] [--json]           gestes de la formule pour la routine de ce jour
    python3 formule.py noter --type reddit_quora --titre "…" [--lien URL] [--statut pret] [--date J]
    python3 formule.py compteur [--mois AAAA-MM] [--json] [--dans donnees/semaine.json]

Pourquoi : une formule vendue est une promesse de volume (25 pages, 8 réponses de
communauté, 2 articles invités par mois…). Sans compteur, on découvre en fin de mois
qu'on est loin du compte ; sans réglage, chaque site recopie la routine à la main.
Tout se règle dans le bloc `formule:` de `decupler-seo.config.yml` (SOP 22), et rien
ne s'exécute tant que `formule.nom` n'est pas `performance`.

Ce que la routine produit ici est toujours un brouillon : une réponse Reddit ou Quora,
un article invité, un message de demande d'avis partent au lot de la page de suivi et
c'est le propriétaire qui poste ou envoie, depuis son compte. Le journal
`journal/formule.csv` distingue donc ce que la machine a préparé (`pret`) de ce que
le propriétaire a fait (`publie`, `envoye`) : le compteur dit de qui on attend quoi.

Bibliothèque standard uniquement : ce script tourne dans les routines cloud.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import lire_liste, lire_valeur, racine_projet  # noqa: E402

FORMULES = ("performance",)
# Valeurs prudentes : 4 pages par semaine tant que la limite d'usage n'est pas tranchée,
# LinkedIn hors routine tant que le propriétaire n'a pas décidé.
DEFAUTS = {"pages_par_semaine": 4, "reddit_quora_par_semaine": 2, "articles_invites_par_mois": 2,
           "avis_mensuel": True, "etude_trimestrielle": True, "rappel_video": True, "linkedin": "off"}
TYPES = ("page", "reddit_quora", "article_invite", "avis", "etude", "video", "linkedin")
LIBELLES = {"page": "pages neuves", "reddit_quora": "réponses Reddit ou Quora", "article_invite": "articles invités",
            "avis": "point avis du mois", "etude": "étude trimestrielle", "video": "rappel vidéo et webinaire",
            "linkedin": "posts LinkedIn (brouillons)"}
# Qui doit agir pour qu'un brouillon prêt devienne visible : jamais la routine.
GESTE_PROPRIETAIRE = {"reddit_quora": "poster depuis son compte", "article_invite": "envoyer le pitch",
                      "avis": "envoyer les demandes et publier les réponses", "video": "choisir et tourner",
                      "linkedin": "publier", "page": "valider le brouillon", "etude": "valider la page d'étude"}
STATUTS = ("pret", "publie", "envoye", "refuse")
COLONNES = ["date", "type", "titre", "lien", "statut", "note"]
MOIS_ETUDE = (1, 4, 7, 10)
NON_APPLICABLES = ("reddit_quora", "article_invite", "avis", "etude", "video", "linkedin")


# ─── Réglages (testés) ────────────────────────────────────────────

def _entier(cle: str, defaut: int) -> int:
    try:
        return int(float(lire_valeur(f"formule.{cle}") or defaut))
    except ValueError:
        return defaut


def _booleen(cle: str, defaut: bool) -> bool:
    v = lire_valeur(f"formule.{cle}").strip().lower()
    if not v:
        return defaut
    return v in ("true", "oui", "yes", "on", "1")


def _mois_etude() -> tuple[int, ...]:
    """Mois de l'étude trimestrielle (`formule.etude_mois`, ex. [3, 6, 9, 12]) ; défaut : 1, 4, 7, 10."""
    mois = []
    for v in lire_liste("formule.etude_mois"):
        try:
            if 1 <= int(v) <= 12:
                mois.append(int(v))
        except ValueError:
            continue
    return tuple(mois) or MOIS_ETUDE


def reglages() -> dict:
    nom = lire_valeur("formule.nom").strip().lower()
    pps = _entier("pages_par_semaine", DEFAUTS["pages_par_semaine"])
    linkedin = lire_valeur("formule.linkedin").strip().lower() or DEFAUTS["linkedin"]
    if linkedin in ("false", "non", "no", "0"):
        linkedin = "off"
    return {
        "nom": nom if nom in FORMULES else "",
        "active": nom in FORMULES,
        "proprietaire": lire_valeur("pilotage.proprietaire").strip() or "propriétaire",
        "pages_par_semaine": pps,
        "pages_par_mois": _entier("pages_par_mois", pps * 4),
        "reddit_quora_par_semaine": _entier("reddit_quora_par_semaine", DEFAUTS["reddit_quora_par_semaine"]),
        "communautes": lire_liste("formule.communautes"),
        "articles_invites_par_mois": _entier("articles_invites_par_mois", DEFAUTS["articles_invites_par_mois"]),
        "avis_mensuel": _booleen("avis_mensuel", DEFAUTS["avis_mensuel"]),
        "avis_plateformes": lire_liste("formule.avis_plateformes"),
        "etude_trimestrielle": _booleen("etude_trimestrielle", DEFAUTS["etude_trimestrielle"]),
        "etude_mois": _mois_etude(),
        "rappel_video": _booleen("rappel_video", DEFAUTS["rappel_video"]),
        "linkedin": linkedin,
        "non_applicable": [x for x in lire_liste("formule.non_applicable") if x in NON_APPLICABLES],
    }


def plafond_pages_neuves() -> int | None:
    """Plafond hebdomadaire des pages neuves : celui de la formule quand elle est active,
    sinon `cycle.pages_neuves_par_semaine_max` (None s'il n'est pas réglé)."""
    r = reglages()
    if r["active"]:
        return r["pages_par_semaine"]
    try:
        v = lire_valeur("cycle.pages_neuves_par_semaine_max")
        return int(v) if v else None
    except ValueError:
        return None


def applicable(r: dict, geste: str) -> bool:
    if geste in r["non_applicable"]:
        return False
    return {"avis": r["avis_mensuel"], "etude": r["etude_trimestrielle"], "video": r["rappel_video"],
            "linkedin": r["linkedin"] != "off",
            "reddit_quora": r["reddit_quora_par_semaine"] > 0,
            "article_invite": r["articles_invites_par_mois"] > 0}.get(geste, True)


def cibles_du_mois(r: dict, mois: str) -> dict:
    """Ce que la formule promet pour ce mois, par type (0 = rien de promis ce mois-ci)."""
    m = int(mois[5:7])
    c = {"page": r["pages_par_mois"], "reddit_quora": r["reddit_quora_par_semaine"] * 4,
         "article_invite": r["articles_invites_par_mois"], "avis": 1, "video": 1,
         "etude": 1 if m in r.get("etude_mois", MOIS_ETUDE) else 0, "linkedin": 0}
    return {t: (n if t == "page" or applicable(r, t) else 0) for t, n in c.items()}


def premier_passage_du_mois(jour: dt.date) -> bool:
    return jour.day <= 7


def gestes(r: dict, jour: dt.date) -> list[dict]:
    """Les gestes de la formule pour la routine de ce jour (vide si la formule n'est pas active)."""
    if not r["active"]:
        return []
    qui = r["proprietaire"]
    g = []
    if applicable(r, "reddit_quora"):
        ou = ", ".join(r["communautes"]) or "fils de la semaine (seo-reddit-communautes)"
        g.append({"etape": "formule-communautes", "type": "reddit_quora", "niveau": "proposer",
                  "quoi": f"{r['reddit_quora_par_semaine']} réponse(s) Reddit ou Quora rédigées ({ou}) : lien, pourquoi ce fil, "
                          f"réponse utile d'abord, règles du forum lues ; au lot --qui {qui}, qui poste depuis son compte"})
    if r["linkedin"] != "off" and "linkedin" not in r["non_applicable"]:
        g.append({"etape": "formule-linkedin", "type": "linkedin", "niveau": "proposer",
                  "quoi": f"Posts LinkedIn rédigés en brouillon au lot (--qui {qui}) : la routine ne publie jamais"})
    if premier_passage_du_mois(jour):
        if applicable(r, "article_invite"):
            g.append({"etape": "formule-articles-invites", "type": "article_invite", "niveau": "proposer",
                      "quoi": f"{r['articles_invites_par_mois']} article(s) invité(s) : média cible (relevé IA, "
                              f"recherche/hors-site/cibles.csv), angle, plan, brouillon complet ; {qui} envoie le pitch"})
        if applicable(r, "avis"):
            pf = ", ".join(r["avis_plateformes"]) or "plateformes de geo-avis-plateformes selon l'activité"
            g.append({"etape": "formule-avis", "type": "avis", "niveau": "proposer",
                      "quoi": f"Avis (SOP 21) sur {pf} : état des fiches, réponses prêtes aux avis sans réponse, "
                              f"clients à solliciter et message prêt ; {qui} envoie"})
        if applicable(r, "video"):
            g.append({"etape": "formule-video", "type": "video", "niveau": "proposer",
                      "quoi": "Rappel vidéo et webinaire : 3 sujets de vidéo tirés des questions du mois, 2 propositions "
                              "de webinaire (client, partenaire) ; rien n'est envoyé à un invité"})
        if jour.month in r.get("etude_mois", MOIS_ETUDE) and applicable(r, "etude"):
            g.append({"etape": "formule-etude", "type": "etude", "niveau": "proposer",
                      "quoi": "Étude trimestrielle (etude.py) : tableaux, réponses brutes publiées en CSV à côté des totaux, "
                              "chiffres dans memoire/faits.md avant toute page"})
    g.append({"etape": "formule-compteur", "type": "", "niveau": "auto",
              "quoi": "Compteur du pilote dans le bilan : formule.py compteur --dans donnees/semaine.json"})
    return g


# ─── Journal et compteur ──────────────────────────────────────────

def chemin_journal() -> Path:
    return racine_projet() / "journal" / "formule.csv"


def lire_csv(f: Path) -> list[dict]:
    if not f.is_file():
        return []
    with f.open(encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h))


def noter(type_: str, titre: str, lien: str = "", statut: str = "pret", date: str = "", note: str = "") -> dict:
    if type_ not in TYPES:
        raise SystemExit(f"✗ type « {type_} » : attendu {', '.join(TYPES)}")
    if statut not in STATUTS:
        raise SystemExit(f"✗ statut « {statut} » : attendu {', '.join(STATUTS)}")
    f = chemin_journal()
    lignes = lire_csv(f)
    ligne = {"date": date or dt.date.today().isoformat(), "type": type_, "titre": titre.strip(),
             "lien": lien.strip(), "statut": statut, "note": note.strip()}
    # Un même élément (type + lien, ou type + titre) change de statut, il ne se compte pas deux fois.
    cle = (type_, ligne["lien"] or ligne["titre"].lower())
    existant = next((l for l in lignes if (l.get("type"), l.get("lien") or (l.get("titre") or "").lower()) == cle), None)
    if existant:
        existant.update({k: v for k, v in ligne.items() if v and k != "date"})
        ligne = existant
    else:
        lignes.append(ligne)
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=COLONNES, extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)
    return ligne


def compter(r: dict, mois: str, journal: list[dict], modifications: list[dict]) -> dict:
    """Sortis du mois par type, face à la cible ; ce qui attend le propriétaire ; ce qui manque."""
    cibles = cibles_du_mois(r, mois)
    du_mois = [l for l in journal if (l.get("date") or "").startswith(mois) and l.get("statut") != "refuse"]
    pages = {(l.get("lien") or l.get("titre") or "").rstrip("/") for l in du_mois if l.get("type") == "page"}
    # Une page neuve journalisée (seo-journal-mesure) compte aussi, sans doublon avec le journal de la formule.
    pages |= {(l.get("url") or "").rstrip("/") for l in modifications
              if (l.get("date") or "").startswith(mois) and (l.get("type") or "").strip() == "page-neuve" and l.get("url")}
    pages.discard("")
    lignes = []
    for t in TYPES:
        sortis = len(pages) if t == "page" else sum(1 for l in du_mois if l.get("type") == t)
        en_attente = sum(1 for l in du_mois if l.get("type") == t and l.get("statut") == "pret")
        na = t != "page" and not applicable(r, t)
        cible = cibles[t]
        lignes.append({"type": t, "libelle": LIBELLES[t], "cible": cible, "sortis": sortis,
                       "manque": max(0, cible - sortis), "attend_proprietaire": 0 if t == "page" else en_attente,
                       "geste_proprietaire": GESTE_PROPRIETAIRE.get(t, ""), "non_applicable": na})
    return {"mois": mois, "formule": r["nom"], "proprietaire": r["proprietaire"], "lignes": lignes}


def ligne_bilan(c: dict) -> str:
    """Une phrase pour le bilan de la page de suivi : ce qui est sorti, face à la cible."""
    parts = []
    for l in c["lignes"]:
        if l["non_applicable"] or (l["cible"] == 0 and l["sortis"] == 0):
            continue
        parts.append(f"{l['libelle']} {l['sortis']}/{l['cible']}" if l["cible"] else f"{l['libelle']} {l['sortis']}")
    attente = [f"{l['attend_proprietaire']} {l['libelle']} ({l['geste_proprietaire']})"
               for l in c["lignes"] if l["attend_proprietaire"]]
    texte = f"Pilote {c['formule'].capitalize()} {c['mois']} : " + ", ".join(parts) + "."
    if attente:
        texte += f" Attend {c['proprietaire']} : " + ", ".join(attente) + "."
    return texte


def compteur_markdown(c: dict) -> str:
    lignes = [f"# Compteur du pilote {c['formule']} · {c['mois']}", "",
              "| Type | Cible | Sortis | Manque | Attend " + c["proprietaire"] + " |", "|---|---|---|---|---|"]
    for l in c["lignes"]:
        if l["non_applicable"]:
            lignes.append(f"| {l['libelle']} | ne s'applique pas | | | |")
            continue
        lignes.append(f"| {l['libelle']} | {l['cible']} | {l['sortis']} | {l['manque']} | "
                      f"{l['attend_proprietaire'] or ''}{(' : ' + l['geste_proprietaire']) if l['attend_proprietaire'] else ''} |")
    return "\n".join(lignes) + "\n"


def inserer_dans_semaine(fichier: Path, texte: str) -> None:
    """Ajoute la ligne du pilote à la synthèse du mois de semaine.json (remplace celle d'avant)."""
    data = json.loads(fichier.read_text(encoding="utf-8")) if fichier.is_file() else {}
    autres = [p for p in (data.get("synthese") or "").split("\n") if p.strip() and not p.startswith("Pilote ")]
    data["synthese"] = "\n".join([texte, *autres])
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


# ─── Commandes ────────────────────────────────────────────────────

def cmd_etat(a) -> int:
    r = reglages()
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    if not r["active"]:
        print("  Aucune formule active (formule.nom vide ou « aucune ») : routine standard.")
        return 0
    print(f"  Formule {r['nom']} · propriétaire : {r['proprietaire']}")
    for k in ("pages_par_semaine", "pages_par_mois", "reddit_quora_par_semaine", "articles_invites_par_mois",
              "avis_mensuel", "etude_trimestrielle", "rappel_video", "linkedin"):
        print(f"    {k}: {r[k]}")
    if r["non_applicable"]:
        print(f"    ne s'applique pas : {', '.join(r['non_applicable'])}")
    return 0


def cmd_plan(a) -> int:
    r = reglages()
    g = gestes(r, dt.date.fromisoformat(a.date))
    if a.json:
        print(json.dumps(g, ensure_ascii=False, indent=1))
    elif not g:
        print("  Aucune formule active : aucun geste en plus.")
    else:
        print(f"  Formule {r['nom']} · pages neuves : {r['pages_par_semaine']} au plus cette semaine")
        for x in g:
            print(f"  - [{x['niveau']}] {x['quoi']}")
    return 0


def cmd_noter(a) -> int:
    l = noter(a.type, a.titre, a.lien or "", a.statut, a.date or "", a.note or "")
    print(f"  ✓ {LIBELLES[l['type']]} · {l['statut']} : {l['titre']}")
    return 0


def cmd_compteur(a) -> int:
    r = reglages()
    if not r["active"]:
        print("  Aucune formule active : pas de compteur.")
        return 0
    racine = racine_projet()
    c = compter(r, a.mois, lire_csv(chemin_journal()), lire_csv(racine / "journal" / "modifications.csv"))
    texte = ligne_bilan(c)
    if a.dans:
        inserer_dans_semaine(Path(a.dans), texte)
    if a.json:
        print(json.dumps(c | {"bilan": texte}, ensure_ascii=False, indent=1))
    else:
        print(compteur_markdown(c))
        print(texte)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Formule vendue au client : réglages, gestes de la semaine, compteur")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("etat")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=cmd_etat)
    p = sub.add_parser("plan")
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=cmd_plan)
    p = sub.add_parser("noter")
    p.add_argument("--type", required=True, choices=TYPES)
    p.add_argument("--titre", required=True)
    p.add_argument("--lien")
    p.add_argument("--statut", default="pret", choices=STATUTS)
    p.add_argument("--date")
    p.add_argument("--note")
    p.set_defaults(f=cmd_noter)
    p = sub.add_parser("compteur")
    p.add_argument("--mois", default=dt.date.today().strftime("%Y-%m"))
    p.add_argument("--json", action="store_true")
    p.add_argument("--dans", help="semaine.json du bilan : la ligne du pilote entre dans sa synthèse")
    p.set_defaults(f=cmd_compteur)
    a = ap.parse_args()
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
