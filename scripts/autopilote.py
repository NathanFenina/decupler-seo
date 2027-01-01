#!/usr/bin/env python3
"""Pilote automatique d'un site : décider quoi faire cette semaine, selon la phase du site.

    python3 autopilote.py phase                 lancement, croissance ou maturité, avec les chiffres
    python3 autopilote.py plan [--date J]       le plan de la routine → rapports/runs/<J>-plan.md (+ .json)
    python3 autopilote.py cloture [--date J]    contrôle de fin de routine (code 1 si un point manque)

Pourquoi : sur un site jeune, chaque retouche de title, de meta ou de section se
journalise mais ne se juge jamais (moins de 100 impressions par page) ; on
accumule des centaines de modifications « insuffisant » et la boucle
d'apprentissage ne produit rien. Le pilote décide donc d'abord la PHASE, et la
phase décide du travail :

    lancement   peu de pages visibles → pages neuves du plan validé, indexation,
                autorité hors site (en proposition), maillage vers les pages neuves.
                Aucune retouche de title/meta/section sur une page non jugeable.
                Mesure au niveau du cluster et du site, à J+56.
    croissance  assez de pages jugeables → quick wins sur les pages jugeables
                (position 4 à 20), clusters à compléter, pages neuves BOFU.
    maturité    trafic installé → défense (pages en baisse), conversion (pages
                visitées sans demande), rafraîchissement.

Le plan liste aussi ce qui revient chaque mois (suivi des prompts, GA4, segments,
tableau de bord, rapport) et le niveau d'autonomie de chaque geste (config
`autonomie`). La routine exécute le plan, puis `cloture` vérifie qu'elle a laissé
une trace propre.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import charger_env, lire_valeur, racine_projet  # noqa: E402
import formule  # noqa: E402

PHASES = ("lancement", "croissance", "maturite")
AUTONOMIE_DEFAUT = {
    "releves": "auto",          # mesures, instantanés, relevés IA, rapports, état
    "brouillons": "auto",       # briefs, recherches, brouillons relus au seuil
    "publication": "valider",   # mise en ligne d'une page neuve ou réécrite
    "fusion_pr": "valider",     # fusion d'une PR dans la branche qui publie
    "retouches": "proposer",    # title, meta, FAQ, section : proposées une par une
    "hors_site": "proposer",    # annuaires, mentions, profils, Reddit : jamais seul
}
NIVEAUX = ("auto", "proposer", "valider")
TYPES_JOURNAL = {"title", "meta", "faq", "schema", "maillage", "contenu", "reecriture-section",
                 "page-neuve", "technique", "conversion"}
RETOUCHES = {"title", "meta", "faq", "reecriture-section", "contenu"}
# La porte du barème, sur chaque page neuve : rien ne part au lot sans son verdict « passe ».
BAREME = {"etape": "bareme", "quoi": "Agent seo-relecteur-bareme sur chaque page neuve (bareme.py passer : "
                                     "contrôle strict, humanisation, 6 notes, challenger « bat le top 5 », chiffres dans "
                                     "faits.md) ; 2 tours au plus, questions au propriétaire dans le lot", "niveau": "auto"}


# ─── Décisions pures (testées) ────────────────────────────────────

def reglages() -> dict:
    def entier(cle, defaut):
        try:
            return int(float(lire_valeur(f"autopilote.{cle}") or defaut))
        except ValueError:
            return defaut
    f = formule.reglages()
    return {
        "phase": lire_valeur("autopilote.phase").strip().lower(),
        # Une formule vendue (SOP 22) fixe le rythme des pages neuves : son plafond prime.
        "pages_neuves_semaine": f["pages_par_semaine"] if f["active"] else entier("pages_neuves_semaine", 3),
        "formule": f,
        "propositions_max": entier("propositions_max", 5),
        "impressions_page_min": entier("impressions_page_min", 100),
        "autonomie": {k: (lire_valeur(f"autonomie.{k}") or v).strip().lower() for k, v in AUTONOMIE_DEFAUT.items()},
    }


def calculer_phase(m: dict, seuil_page: int = 100) -> tuple[str, str]:
    """Phase et raison, à partir des mesures Search Console des 28 derniers jours.

    m : clics, impressions, pages (liste de {page, impressions, clics, position}), pages_sitemap.
    """
    if not m or m.get("impressions") is None:
        return "lancement", "aucune donnée Search Console : on traite le site comme neuf"
    jugeables = [p for p in m.get("pages", []) if p.get("impressions", 0) >= seuil_page]
    total = max(m.get("pages_sitemap") or len(m.get("pages", [])) or 1, 1)
    part = len(jugeables) / total
    raison = (f"{m['clics']:.0f} clics, {m['impressions']:.0f} impressions sur 28 jours ; "
              f"{len(jugeables)} page(s) jugeable(s) (≥ {seuil_page} impressions) sur {total}")
    if len(jugeables) < 10 or part < 0.3 or m["clics"] < 50:
        return "lancement", raison
    if m["clics"] < 1000:
        return "croissance", raison
    return "maturite", raison


def pages_jugeables(m: dict, seuil_page: int = 100) -> list[dict]:
    return sorted((p for p in (m or {}).get("pages", []) if p.get("impressions", 0) >= seuil_page),
                  key=lambda p: -p["impressions"])


def quick_wins(m: dict, seuil_page: int = 100) -> list[dict]:
    """Pages jugeables en position 4 à 20 : là où une retouche peut se mesurer."""
    return [p for p in pages_jugeables(m, seuil_page) if 4 <= p.get("position", 99) <= 20][:10]


def premier_passage_du_mois(jour: dt.date) -> bool:
    """La routine est hebdomadaire : un seul de ses passages tombe du 1er au 7,
    quel que soit le jour choisi (vendredi par défaut depuis la 3.24.0)."""
    return jour.day <= 7


def taches(phase: str, r: dict, m: dict, jour: dt.date, echeances: int) -> list[dict]:
    """Le plan : chaque tâche avec son niveau d'autonomie et ce qui la borne."""
    a = r["autonomie"]
    t = [
        {"etape": "controle", "quoi": "Contrôle du site (seo_live.py, robots, sitemap, pages clés)", "niveau": "auto"},
        {"etape": "chiffres", "quoi": "gsc.py instantane, puis journal.py mesurer-tout --auto "
                                      f"({echeances} mesure(s) arrivée(s) à échéance) et journal.py bilan --ecrire",
         "niveau": a["releves"]},
        {"etape": "indexation", "quoi": "indexation.py auto puis suivre ; pages non indexées → rapports/a-valider.md",
         "niveau": "auto"},
        {"etape": "valide", "quoi": "Page de suivi : exécuter les actions validées, la remarque de l'humain fait foi",
         "niveau": "auto"},
        {"etape": "notes", "quoi": "notes/ #a-traiter → actions ou décisions", "niveau": "auto"},
    ]
    n = r["pages_neuves_semaine"]
    jug = pages_jugeables(m, r["impressions_page_min"])
    if phase == "lancement":
        t += [
            {"etape": "contenu", "quoi": f"Jusqu'à {n} page(s) neuve(s) BOFU du plan validé, top 5 lu, relecture ≥ seuil",
             "niveau": a["publication"]},
            dict(BAREME),
            {"etape": "maillage", "quoi": "Liens depuis les pages existantes vers chaque page neuve (3 à 5)",
             "niveau": a["publication"]},
            {"etape": "autorite", "quoi": "Hors site : annuaires du secteur, fiche Google, profils, mentions "
                                          "(les domaines cités par les IA d'abord)", "niveau": a["hors_site"]},
            {"etape": "interdit", "quoi": "Aucune retouche de title, meta, FAQ ou section sur une page sous "
                                          f"{r['impressions_page_min']} impressions : elle ne se mesurera pas",
             "niveau": "-"},
        ]
        qw = quick_wins(m, r["impressions_page_min"])
        if qw:
            t.append({"etape": "quick-wins", "quoi": f"Seules pages où une retouche se mesure ({len(qw)}, position 4 à 20) : "
                                                     + ", ".join(p["page"] for p in qw[:5]),
                      "niveau": a["retouches"], "pages": [p["page"] for p in qw]})
    elif phase == "croissance":
        qw = quick_wins(m, r["impressions_page_min"])
        t += [
            {"etape": "quick-wins", "quoi": f"Retouches sur {len(qw)} page(s) jugeable(s) en position 4 à 20 : "
                                            + ", ".join(p["page"] for p in qw[:5]), "niveau": a["retouches"],
             "pages": [p["page"] for p in qw]},
            {"etape": "contenu", "quoi": f"Jusqu'à {n} page(s) neuve(s) pour compléter les clusters qui rankent",
             "niveau": a["publication"]},
            dict(BAREME),
            {"etape": "autorite", "quoi": "Hors site sur les clusters prioritaires", "niveau": a["hors_site"]},
        ]
    else:
        t += [
            {"etape": "defense", "quoi": "Pages en baisse sur 28 jours (gsc.py perf --par page --compare)",
             "niveau": a["retouches"]},
            {"etape": "conversion", "quoi": "Pages visitées sans demande (ga4.py leads) : appel à l'action, preuve, formulaire",
             "niveau": a["retouches"]},
            {"etape": "fraicheur", "quoi": "Rafraîchir les pages clés dont les faits datent de plus de 6 mois",
             "niveau": a["publication"]},
        ]
    if premier_passage_du_mois(jour):
        mois = (jour.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
        t += [
            {"etape": "mensuel", "quoi": f"suivi.py positions ; suivi.py prompts --repetitions 3 ; ga4.py mensuel --mois {mois} ; "
                                         f"gsc.py segments --mois {mois} ; pipeline.py verifier puis tableau --mois {mois}",
             "niveau": a["releves"]},
            {"etape": "rapport", "quoi": "Rapport du mois et propositions du mois (pilotage.py proposer)", "niveau": a["releves"]},
            {"etape": "veille", "quoi": "Veille qualité : 10 pages relues face à la SERP du moment", "niveau": a["releves"]},
        ]
    # Formule vendue au client (SOP 22) : ses gestes s'ajoutent, seulement si formule.nom == performance.
    t += formule.gestes(r.get("formule") or {"active": False}, jour)
    t += [
        {"etape": "propositions", "quoi": f"{r['propositions_max']} propositions au plus sur la page de suivi, "
                                          "classées par valeur (pipeline.py) : on n'en produit pas plus qu'on ne peut en valider",
         "niveau": "proposer"},
        {"etape": "cloture", "quoi": "Journal de run, état court, page de suivi republiée, autopilote.py cloture",
         "niveau": "auto"},
    ]
    return t


def controler_journal(lignes: list[dict], depuis: str, jugeables: set[str], seuil: int) -> list[str]:
    """Écarts de la semaine : types hors liste (le bilan ne sait pas les compter),
    retouches sur des pages non jugeables (elles ne se mesureront pas)."""
    pb = []
    for l in lignes:
        if (l.get("date") or "") < depuis:
            continue
        typ = (l.get("type") or "").strip()
        if typ not in TYPES_JOURNAL:
            pb.append(f"journal #{l.get('id')} : type « {typ} » hors liste ({', '.join(sorted(TYPES_JOURNAL))})")
        url = (l.get("url") or "").rstrip("/")
        if typ in RETOUCHES and jugeables is not None and url and url not in jugeables:
            try:
                imp = float(l.get("impressions_avant") or 0)
            except ValueError:
                imp = 0
            if imp < seuil:
                pb.append(f"journal #{l.get('id')} : {typ} sur {url} ({imp:.0f} impressions) : non mesurable, "
                          "à éviter en phase de lancement")
    return pb


# ─── Données ──────────────────────────────────────────────────────

def mesurer_site() -> dict | None:
    try:
        import gsc
        site = gsc.site_par_defaut()
        debut, fin = gsc.fenetre(28)
        tot = gsc.requete(site, [], debut, fin, 1)
        pages = gsc.requete(site, ["page"], debut, fin, 5000)
    except Exception as exc:  # pas d'accès : le plan part en phase lancement, et le dit
        return {"erreur": str(exc)[:200], "impressions": None}
    t = tot[0] if tot else {"clicks": 0, "impressions": 0}
    m = {"site": site, "debut": debut, "fin": fin, "clics": t.get("clicks", 0), "impressions": t.get("impressions", 0),
         "pages": [{"page": r["keys"][0].rstrip("/"), "clics": r["clicks"], "impressions": r["impressions"],
                    "position": round(r["position"], 1)} for r in pages]}
    try:
        import cartographie
        dom = lire_valeur("projet.domaine").rstrip("/")
        m["pages_sitemap"] = len(cartographie.lire_sitemap(dom + "/sitemap.xml")) if dom else 0
    except Exception:
        m["pages_sitemap"] = 0
    return m


def lire_csv(f: Path) -> list[dict]:
    if not f.is_file():
        return []
    with f.open(encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h))


def echeances_dues(racine: Path, jour: dt.date) -> int:
    j = jour.isoformat()
    return sum(1 for l in lire_csv(racine / "journal" / "modifications.csv")
               if not l.get("verdict") and l.get("date_mesure") and l["date_mesure"] <= j)


def plan_markdown(p: dict) -> str:
    lignes = [f"# Plan de la routine du {p['date']}", "",
              f"**Phase : {p['phase']}** ({p['raison']}).", ""]
    if p.get("phase_forcee"):
        lignes.append("_Phase fixée dans la config (autopilote.phase)._\n")
    if p.get("formule"):
        lignes.append(f"**Formule {p['formule']}** (SOP 22) : {p.get('pages_neuves_semaine')} page(s) neuve(s) au plus "
                      "cette semaine ; gestes « formule-… » ci-dessous, compteur du pilote dans le bilan.\n")
    lignes += ["| Étape | Quoi | Autonomie |", "|---|---|---|"]
    lignes += [f"| {t['etape']} | {t['quoi']} | {t['niveau']} |" for t in p["taches"]]
    lignes += ["", "Autonomie : **auto** = la routine fait ; **proposer** = une action « a-valider » sur la page "
               "de suivi, une par geste, avec sa raison chiffrée ; **valider** = la routine prépare (PR, brouillon) "
               "et attend le go.", "", "## Journal de run", "", "_À compléter au fil de la routine._", ""]
    return "\n".join(lignes)


# ─── Commandes ────────────────────────────────────────────────────

def construire_plan(racine: Path, jour: dt.date, m: dict | None = None) -> dict:
    r = reglages()
    m = mesurer_site() if m is None else m
    phase, raison = calculer_phase(m, r["impressions_page_min"])
    forcee = r["phase"] in PHASES
    if forcee:
        phase = r["phase"]
    return {"date": jour.isoformat(), "phase": phase, "raison": raison, "phase_forcee": forcee,
            "mesures": {k: v for k, v in (m or {}).items() if k != "pages"},
            "pages_jugeables": [p["page"] for p in pages_jugeables(m, r["impressions_page_min"])],
            "autonomie": r["autonomie"],
            "formule": r["formule"]["nom"], "pages_neuves_semaine": r["pages_neuves_semaine"],
            "taches": taches(phase, r, m or {}, jour, echeances_dues(racine, jour))}


def cmd_phase(a) -> int:
    r = reglages()
    m = mesurer_site()
    phase, raison = calculer_phase(m, r["impressions_page_min"])
    if m and m.get("erreur"):
        print(f"  ⚠ Search Console : {m['erreur']}")
    print(f"  Phase : {phase} ({raison})" + (f" · fixée à {r['phase']} dans la config" if r["phase"] in PHASES else ""))
    return 0


def cmd_plan(a) -> int:
    racine = racine_projet()
    jour = dt.date.fromisoformat(a.date)
    p = construire_plan(racine, jour)
    dossier = racine / "rapports" / "runs"
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / f"{p['date']}-plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    run = dossier / f"{p['date']}-hebdo.md"
    if not run.is_file():
        run.write_text(plan_markdown(p), encoding="utf-8")
    print(plan_markdown(p))
    print(f"  ✓ {run}")
    return 0


def cmd_cloture(a) -> int:
    racine = racine_projet()
    jour = dt.date.fromisoformat(a.date)
    pb = []
    run = racine / "rapports" / "runs" / f"{jour.isoformat()}-hebdo.md"
    if not run.is_file():
        pb.append(f"journal de run absent : {run.relative_to(racine)}")
    elif "_À compléter au fil de la routine._" in run.read_text(encoding="utf-8"):
        pb.append("journal de run jamais complété (section « Journal de run » vide)")
    etat = racine / "memoire" / "etat.md"
    if not etat.is_file() or dt.date.fromtimestamp(etat.stat().st_mtime) < jour:
        pb.append("memoire/etat.md pas réécrit aujourd'hui (etat_court.py ecrire --en-cours \"…\")")
    plan_f = racine / "rapports" / "runs" / f"{jour.isoformat()}-plan.json"
    plan = json.loads(plan_f.read_text(encoding="utf-8")) if plan_f.is_file() else {}
    jug = set(plan.get("pages_jugeables", [])) if plan.get("phase") == "lancement" else None
    depuis = (jour - dt.timedelta(days=6)).isoformat()
    pb += controler_journal(lire_csv(racine / "journal" / "modifications.csv"), depuis, jug,
                            reglages()["impressions_page_min"])
    for x in pb:
        print(f"  ⚠ {x}")
    if not pb:
        print("  ✓ Clôture propre : journal de run, état court, journal de modifications conformes.")
    return 1 if pb else 0


def main() -> int:
    charger_env()
    ap = argparse.ArgumentParser(description="Pilote automatique : phase, plan de la semaine, clôture")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("phase").set_defaults(f=cmd_phase)
    for nom, f in (("plan", cmd_plan), ("cloture", cmd_cloture)):
        p = sub.add_parser(nom)
        p.add_argument("--date", default=dt.date.today().isoformat())
        p.set_defaults(f=f)
    a = ap.parse_args()
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
