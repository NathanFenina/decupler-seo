#!/usr/bin/env python3
"""GA4 : d'où viennent les visites et, surtout, d'où viennent les demandes.

    python3 ga4.py canaux   [--jours 28]   sessions et événements clés par canal
    python3 ga4.py ia       [--jours 28]   visites venues des assistants IA : source × page d'arrivée
    python3 ga4.py leads    [--jours 28]   formulaires, rendez-vous, appels : page d'arrivée × famille de source
    python3 ga4.py evenements [--jours 28] nombre de chaque événement (pour repérer les noms réels)
    python3 ga4.py mensuel  [--mois AAAA-MM] tout ce qui précède → donnees/ga4-AAAA-MM.json (lu par pipeline.py)

Propriété : GA4_PROPERTY_ID, sinon `mesure.ga4_propriete` dans la config du projet.
Accès : le compte de service de la Search Console (GSC_SA_JSON ou GSC_CREDENTIALS_JSON),
ajouté en Lecteur sur la propriété GA4. Lecture seule. Aucune valeur de secret n'est affichée.

Pourquoi un regex IA à nous plutôt que le canal « AI Assistant » de GA4 : ce canal par défaut
oublie une partie des assistants et range AI Overviews / AI Mode dans Organic. On classe donc
chaque session nous-mêmes (famille_source) et on affiche les deux.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import charger_env, lire_liste, lire_valeur, racine_projet  # noqa: E402

SCOPE = "https://www.googleapis.com/auth/analytics.readonly"

# Référents des assistants IA. À revoir chaque trimestre : de nouveaux assistants apparaissent.
# Même motif à coller dans GA4 (Admin › Groupes de canaux › canal « IA » placé AVANT Referral et Organic),
# condition « Source correspond à l'expression régulière ».
REGEX_IA = (r"(^|[/.:@?&=])(chatgpt\.com|chat-gpt\.org|openai\.com|perplexity|gemini\.google\.com|"
            r"bard\.google\.com|copilot\.microsoft\.com|edgepilot|edgeservices|claude\.ai|deepseek\.com|"
            r"grok\.com|x\.ai|you\.com|mistral\.ai|chat\.mistral|meta\.ai|nimble\.ai|iask\.ai|phind\.com|"
            r"poe\.com)([/.:@?&#=]|$)")
_IA = re.compile(REGEX_IA, re.I)

# Événements de demande, par famille. La config du projet peut les remplacer
# (mesure.evenements_formulaire, mesure.evenements_rdv, mesure.evenements_appel).
EVENEMENTS_DEFAUT = {
    "formulaire": ["generate_lead", "form_submit", "lead_form_submit", "devis", "quote_submit", "contact"],
    "rdv": ["rdv", "booking", "calendly_event_scheduled", "schedule_appointment", "book_appointment"],
    "appel": ["click_tel", "phone_click", "tel_click", "click_whatsapp", "whatsapp_click", "appel"],
}


class ErreurGA4(Exception):
    pass


def famille_source(source: str, support: str = "", canal: str = "") -> str:
    """Range une session dans une des familles du tableau de bord : google, ia, linkedin, autre."""
    s, m, c = (source or "").lower(), (support or "").lower(), (canal or "").lower()
    if _IA.search(s) or c in ("ia", "ai assistant"):
        return "ia"
    if "linkedin" in s or s in ("lnkd.in",):
        return "linkedin"
    if "google" in s and m in ("organic", "") and c not in ("paid search", "cross-network"):
        return "google"
    if m == "organic" or c == "organic search":
        return "moteurs"
    if c == "direct" or s in ("(direct)", "direct"):
        return "direct"
    return "autre"


def evenements_leads() -> dict[str, list[str]]:
    familles = {}
    for nom, defaut in EVENEMENTS_DEFAUT.items():
        familles[nom] = lire_liste(f"mesure.evenements_{nom}") or defaut
    return familles


def type_evenement(nom: str, familles: dict[str, list[str]]) -> str:
    n = nom.lower()
    for famille, noms in familles.items():
        if n in (x.lower() for x in noms):
            return famille
    return ""


def propriete() -> str:
    p = (os.environ.get("GA4_PROPERTY_ID", "").strip() or lire_valeur("mesure.ga4_propriete")
         or lire_valeur("projet.propriete_ga4"))          # ancien emplacement, encore utilisé par des projets
    if not p:
        raise ErreurGA4("Propriété GA4 inconnue : définissez GA4_PROPERTY_ID ou mesure.ga4_propriete "
                        "dans decupler-seo.config.yml (l'identifiant numérique, pas G-XXXX).")
    return p.replace("properties/", "")


def jeton() -> str:
    import gsc  # même clé que la Search Console, autre scope
    sa = gsc._cle_compte_de_service()
    if not sa and os.environ.get("GA4_CREDENTIALS_JSON"):
        from _projet import resoudre
        sa = gsc.lis_cle(resoudre(os.environ["GA4_CREDENTIALS_JSON"]).read_text(encoding="utf-8"))
    if not sa:
        raise ErreurGA4("Aucun compte de service : définissez GSC_SA_JSON (ou GSC_CREDENTIALS_JSON), "
                        "puis ajoutez son adresse en Lecteur sur la propriété GA4.")
    return gsc._jeton_compte_de_service(sa, SCOPE)["access_token"]


def corps_rapport(dimensions: list[str], metriques: list[str], debut: str, fin: str,
                  filtre: dict | None = None, limite: int = 250) -> dict:
    corps = {"dateRanges": [{"startDate": debut, "endDate": fin}],
             "dimensions": [{"name": d} for d in dimensions],
             "metrics": [{"name": m} for m in metriques],
             "orderBys": [{"metric": {"metricName": metriques[0]}, "desc": True}], "limit": limite}
    if filtre:
        corps["dimensionFilter"] = filtre
    return corps


def rapport(tok: str, corps: dict) -> list[dict]:
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{propriete()}:runReport"
    req = urllib.request.Request(url, data=json.dumps(corps).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as rep:
            donnees = json.load(rep)
    except urllib.error.HTTPError as exc:
        raise ErreurGA4(f"GA4 : HTTP {exc.code} : {exc.read().decode(errors='replace')[:300]}") from exc
    noms = [d["name"] for d in corps["dimensions"]] + [m["name"] for m in corps["metrics"]]
    lignes = []
    for row in donnees.get("rows", []):
        valeurs = [v["value"] for v in row["dimensionValues"]] + [v["value"] for v in row["metricValues"]]
        lignes.append(dict(zip(noms, valeurs)))
    return lignes


def fenetre_jours(jours: int) -> tuple[str, str]:
    return f"{jours}daysAgo", "yesterday"


def fenetre_mois(mois: str) -> tuple[str, str]:
    a, m = map(int, mois.split("-"))
    debut = dt.date(a, m, 1)
    fin = (dt.date(a + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
    return debut.isoformat(), min(fin, dt.date.today() - dt.timedelta(days=1)).isoformat()


def _filtre_evenements(noms: list[str]) -> dict:
    return {"filter": {"fieldName": "eventName", "inListFilter": {"values": noms, "caseSensitive": False}}}


def collecter(tok: str, debut: str, fin: str) -> dict:
    """Les quatre vues, prêtes pour le tableau de bord."""
    familles = evenements_leads()
    tous = sorted({n for noms in familles.values() for n in noms})
    canaux = rapport(tok, corps_rapport(["sessionPrimaryChannelGroup"], ["sessions", "keyEvents"], debut, fin))
    sources = rapport(tok, corps_rapport(["sessionSource", "sessionMedium", "sessionPrimaryChannelGroup",
                                          "landingPage"], ["sessions", "keyEvents"], debut, fin, limite=2000))
    leads = rapport(tok, corps_rapport(["eventName", "landingPage", "sessionSource", "sessionMedium",
                                        "sessionPrimaryChannelGroup"], ["eventCount"], debut, fin,
                                       _filtre_evenements(tous), limite=2000))
    evenements = rapport(tok, corps_rapport(["eventName"], ["eventCount"], debut, fin, limite=100))
    return synthese(canaux, sources, leads, evenements, familles, debut, fin)


def synthese(canaux, sources, leads, evenements, familles, debut, fin) -> dict:
    sessions_famille: dict[str, int] = {}
    ia_pages: dict[tuple, int] = {}
    for r in sources:
        fam = famille_source(r["sessionSource"], r["sessionMedium"], r["sessionPrimaryChannelGroup"])
        n = int(float(r["sessions"]))
        sessions_famille[fam] = sessions_famille.get(fam, 0) + n
        if fam == "ia":
            cle = (r["sessionSource"], r["landingPage"])
            ia_pages[cle] = ia_pages.get(cle, 0) + n
    par_page: dict[str, dict] = {}
    par_famille: dict[str, dict] = {}
    for r in leads:
        type_ = type_evenement(r["eventName"], familles)
        if not type_:
            continue
        fam = famille_source(r["sessionSource"], r["sessionMedium"], r["sessionPrimaryChannelGroup"])
        n = int(float(r["eventCount"]))
        page = r["landingPage"] or "(inconnue)"
        p = par_page.setdefault(page, {"formulaire": 0, "rdv": 0, "appel": 0, "par_source": {}})
        p[type_] += n
        p["par_source"][fam] = p["par_source"].get(fam, 0) + n
        f = par_famille.setdefault(fam, {"formulaire": 0, "rdv": 0, "appel": 0})
        f[type_] += n
    vus = {r["eventName"].lower() for r in evenements}
    absents = {fam: [n for n in noms if n.lower() not in vus] for fam, noms in familles.items()}
    return {
        "debut": debut, "fin": fin,
        "canaux": [{"canal": r["sessionPrimaryChannelGroup"], "sessions": int(float(r["sessions"])),
                    "evenements_cles": float(r["keyEvents"])} for r in canaux],
        "sessions_par_famille": sessions_famille,
        "ia_par_page": [{"source": s, "page": p, "sessions": n}
                        for (s, p), n in sorted(ia_pages.items(), key=lambda x: -x[1])],
        "leads_par_page": par_page,
        "leads_par_famille": par_famille,
        "evenements": [{"nom": r["eventName"], "nombre": int(float(r["eventCount"]))} for r in evenements],
        "familles_sans_evenement": [f for f, noms in familles.items()
                                    if not any(n.lower() in vus for n in noms)],
        "noms_attendus_absents": absents,
    }


def afficher(entetes: list[str], lignes: list[list]) -> None:
    if not lignes:
        print("  (aucune donnée sur la période)")
        return
    larg = [min(max(len(str(x)) for x in col), 60) for col in zip(entetes, *lignes)]
    for ligne in [entetes] + lignes:
        print("  " + "  ".join(str(x)[:w].ljust(w) for x, w in zip(ligne, larg)))


def main() -> int:
    charger_env()
    ap = argparse.ArgumentParser(description="GA4 : canaux, visites IA, demandes par page")
    ap.add_argument("vue", choices=["canaux", "ia", "leads", "evenements", "mensuel"])
    ap.add_argument("--jours", type=int, default=28)
    ap.add_argument("--mois", help="AAAA-MM (vue mensuel ; défaut : le mois précédent)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        tok = jeton()
        if a.vue == "mensuel":
            mois = a.mois or (dt.date.today().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
            debut, fin = fenetre_mois(mois)
            res = collecter(tok, debut, fin)
            sortie = racine_projet() / "donnees" / f"ga4-{mois}.json"
            sortie.parent.mkdir(parents=True, exist_ok=True)
            sortie.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"✓ {sortie} ({debut} → {fin})")
            if res["familles_sans_evenement"]:
                print("⚠ Aucun événement mesuré pour : " + ", ".join(res["familles_sans_evenement"])
                      + ". Vérifiez le marquage (GTM) ou déclarez les vrais noms dans mesure.evenements_*.")
            return 0
        debut, fin = fenetre_jours(a.jours)
        res = collecter(tok, debut, fin)
        if a.json:
            print(json.dumps(res, ensure_ascii=False))
            return 0
        print(f"GA4 propriété {propriete()}, {a.jours} derniers jours (jusqu'à hier)\n")
        if a.vue == "canaux":
            afficher(["Canal", "Sessions", "Événements clés"],
                     [[c["canal"], c["sessions"], c["evenements_cles"]] for c in res["canaux"]])
            print()
            afficher(["Famille (notre classement)", "Sessions"],
                     sorted(res["sessions_par_famille"].items(), key=lambda x: -x[1]))
        elif a.vue == "ia":
            afficher(["Source", "Page d'arrivée", "Sessions"],
                     [[r["source"], r["page"], r["sessions"]] for r in res["ia_par_page"][:40]])
        elif a.vue == "leads":
            afficher(["Page d'arrivée", "Formulaires", "RDV", "Appels", "Par source"],
                     [[p, v["formulaire"], v["rdv"], v["appel"],
                       ", ".join(f"{k} {n}" for k, n in sorted(v["par_source"].items(), key=lambda x: -x[1]))]
                      for p, v in sorted(res["leads_par_page"].items(),
                                         key=lambda x: -(x[1]["formulaire"] + x[1]["rdv"] + x[1]["appel"]))])
            if res["familles_sans_evenement"]:
                print("\n⚠ Rien de mesuré pour : " + ", ".join(res["familles_sans_evenement"]))
        else:
            afficher(["Événement", "Nombre"], [[e["nom"], e["nombre"]] for e in res["evenements"]])
    except Exception as exc:  # noqa: BLE001 — on veut un message lisible, pas une trace
        if exc.__class__.__name__ in ("ErreurGA4", "ErreurGSC"):
            print(f"✗ {exc}", file=sys.stderr)
            return 2
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
