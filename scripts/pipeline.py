#!/usr/bin/env python3
"""Du prompt au chiffre d'affaires : la table pivot du mois et son tableau de bord.

Chaque prompt suivi est relié à :
    ses sous-requêtes (fan-out) → son mot-clé principal et ses secondaires → son cluster
    → sa page → ses leads estimés → ses leads réels (GA4 + CRM) → sa valeur.

    python3 pipeline.py verifier                  ce qui manque pour que la chaîne soit complète
    python3 pipeline.py relier [--ecrire]         propose page, mot-clé, cluster des prompts sans page
    python3 pipeline.py construire [--mois M]     → donnees/pipeline-M.csv et .json
    python3 pipeline.py tableau    [--mois M]     → <sorties.dossier>/tableau-de-bord-M.html (autonome)

Entrées (toutes facultatives sauf la première ; ce qui manque est signalé, jamais inventé) :
    recherche/prompts-suivi.csv     les prompts (statut « valide »), avec page_cible, mot_cle, cluster, fan_out
    memoire/cartographie.csv        url → mot-clé principal, secondaires, cluster, volume, prompt principal
    donnees/suivi-prompts.csv       relevés IA du mois (suivi.py prompts) : présence, sources, fan-out observé
    donnees/ga4-M.json              ga4.py mensuel : formulaires, RDV, appels par page d'arrivée et par source
    donnees/leads.csv               le CRM, à la main ou exporté : date,page,source,source_declaree,statut,montant,prompt_id
    donnees/gsc-segments-M.json     gsc.py segments : questions, requêtes longues, marque, IA générative

Hypothèses d'estimation (config, section `mesure`, sinon valeurs par défaut affichées dans le tableau) :
    ctr_attendu 0.033 · taux_conversion 0.02 (visite → demande) · taux_signature 0.2 · panier_moyen 0
Les estimations servent à trier, pas à promettre : le tableau les affiche à côté du réel.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import charger_env, lire_valeur, racine_projet  # noqa: E402

PROMPTS_MIN = 10            # plancher demandé ; 20 à 30 lissent mieux le bruit
DEFAUTS = {"ctr_attendu": 0.033, "taux_conversion": 0.02, "taux_signature": 0.2, "panier_moyen": 0.0}
STATUTS_LEAD = ("lead", "qualifie", "rdv", "devis", "signe")
MOTEURS_ORDRE = ["openai", "gemini", "claude", "perplexity"]
NOMS_MOTEURS = {"openai": "ChatGPT", "gemini": "Gemini", "claude": "Claude", "perplexity": "Perplexity"}
FAMILLES = {"google": "Google", "ia": "IA", "linkedin": "LinkedIn", "moteurs": "Autres moteurs",
            "direct": "Direct", "autre": "Autre"}


# ─── Fonctions pures (testées) ────────────────────────────────────

def chemin(url: str) -> str:
    """URL ou chemin → chemin normalisé (« /page/ »), pour joindre GA4, CRM et cartographie."""
    u = (url or "").strip()
    if not u:
        return ""
    if "://" in u:
        u = urllib.parse.urlparse(u).path or "/"
    u = u.split("?")[0].split("#")[0]
    if not u.startswith("/"):
        u = "/" + u
    return u if u.endswith("/") or "." in u.rsplit("/", 1)[-1] else u + "/"


def vrai(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "oui", "yes")


def nombre(v, defaut: float = 0.0) -> float:
    try:
        return float(str(v).replace(",", ".").replace(" ", "").replace("\u202f", "").replace("€", ""))
    except ValueError:
        return defaut


def hypotheses() -> dict:
    h = {}
    for k, defaut in DEFAUTS.items():
        lu = nombre(lire_valeur(f"mesure.{k}"), defaut)
        h[k] = lu if (lu or k == "panier_moyen") else defaut
    return h


def presence(releves: list[dict]) -> dict:
    """Taux de présence (nommé ou cité), de citation (URL du site en source) et par moteur."""
    if not releves:
        return {"n": 0, "presence": None, "citation": None, "par_moteur": {}}
    par: dict[str, list] = {}
    for r in releves:
        par.setdefault(r.get("moteur", ""), []).append(r)
    return {
        "n": len(releves),
        "presence": sum(vrai(r.get("nomme")) or vrai(r.get("cite")) for r in releves) / len(releves),
        "citation": sum(vrai(r.get("cite")) for r in releves) / len(releves),
        "par_moteur": {m: sum(vrai(r.get("nomme")) or vrai(r.get("cite")) for r in v) / len(v) for m, v in par.items()},
    }


def compter(valeurs: list[str], sep: str = ",") -> list[tuple[str, int]]:
    c: dict[str, int] = {}
    for v in valeurs:
        for x in (v or "").split(sep):
            x = x.strip()
            if x:
                c[x] = c.get(x, 0) + 1
    return sorted(c.items(), key=lambda x: (-x[1], x[0]))


def fan_out(prompt: dict, releves: list[dict], carto: dict | None) -> tuple[list[str], str]:
    """Sous-requêtes : observées chez les moteurs d'abord, puis saisies, puis secondaires de la carto."""
    observees = [q for q, _ in compter([r.get("requetes_web", "") for r in releves], "|")]
    if observees:
        return observees[:12], "observé"
    saisies = [q.strip() for q in (prompt.get("fan_out") or "").split("|") if q.strip()]
    if saisies:
        return saisies, "saisi"
    if carto and carto.get("mots_cles_secondaires"):
        return [q.strip() for q in re.split(r"[|;,]", carto["mots_cles_secondaires"]) if q.strip()][:8], "secondaires"
    return [], ""


def estimer(volume: float, h: dict) -> tuple[float, float]:
    """Leads possibles par mois et valeur signée attendue."""
    leads = volume * h["ctr_attendu"] * h["taux_conversion"]
    return leads, leads * h["taux_signature"] * h["panier_moyen"]


def action(ligne: dict) -> str:
    """La prochaine action, une seule, dans l'ordre de la méthode."""
    if not ligne["page"]:
        return "Aucune page ne répond : la créer depuis un brief (top 5 + fan-out), ou relier une page existante."
    if ligne["presence"] is None:
        return "Jamais mesuré : passer le prompt en « valide » et lancer suivi.py prompts."
    sources = ", ".join(s for s, _ in ligne["sources_top"][:3])
    if ligne["presence"] == 0:
        return ("Absent partout : reverse engineering des sources citées (" + (sources or "aucune")
                + ") ; couvrir le fan-out dans la page ; preuve chiffrée et datée en tête de section.")
    if ligne["citation"] == 0:
        return "Nommé mais jamais en source : rendre la page citable (passage autonome chiffré, auteur, date, données structurées cohérentes)."
    if ligne["presence"] < 0.5:
        return "Présence instable : rafraîchir la page, gagner une mention sur " + (sources or "les sources citées") + "."
    if ligne["leads_reels"] == 0 and ligne["leads_estimes"] >= 0.5:
        return "Visible mais aucune demande : revoir l'appel à l'action, le formulaire et la preuve au-dessus de la ligne de flottaison."
    return "Tenir : mesurer à J+28, ne rien retoucher sans raison."


def joindre(prompts: list[dict], carto_lignes: list[dict], releves: list[dict], ga4: dict | None,
            crm: list[dict], h: dict) -> list[dict]:
    carto_par_page = {chemin(c.get("url", "")): c for c in carto_lignes if c.get("url")}
    carto_par_prompt = {(c.get("prompt_principal") or "").strip().lower(): c for c in carto_lignes
                        if c.get("prompt_principal")}
    leads_ga4 = (ga4 or {}).get("leads_par_page", {})
    leads_ga4 = {chemin(k): v for k, v in leads_ga4.items()}
    out = []
    for p in prompts:
        carto = carto_par_page.get(chemin(p.get("page_cible", ""))) or \
            carto_par_prompt.get((p.get("prompt") or "").strip().lower())
        page = chemin(p.get("page_cible", "")) or (chemin(carto.get("url", "")) if carto else "")
        mes = [r for r in releves if r.get("id") == p.get("id")]
        pres = presence(mes)
        fo, origine = fan_out(p, mes, carto)
        volume = nombre((carto or {}).get("volume", ""))
        est, valeur = estimer(volume, h)
        g = leads_ga4.get(page, {}) if page else {}
        crm_p = [c for c in crm if (page and chemin(c.get("page", "")) == page) or
                 (c.get("prompt_id") and c.get("prompt_id") == p.get("id"))]
        signes = [c for c in crm_p if (c.get("statut") or "").lower() == "signe"]
        ligne = {
            "id": p.get("id", ""), "prompt": p.get("prompt", ""), "funnel": p.get("funnel", ""),
            "cluster": p.get("cluster") or (carto or {}).get("cluster", "") or p.get("silo", ""),
            "page": page,
            "mot_cle_principal": p.get("mot_cle") or (carto or {}).get("mot_cle_principal", ""),
            "mots_cles_secondaires": (carto or {}).get("mots_cles_secondaires", ""),
            "fan_out": fo, "fan_out_origine": origine, "volume": volume,
            "presence": pres["presence"], "citation": pres["citation"], "par_moteur": pres["par_moteur"],
            "releves": pres["n"],
            "concurrents": compter([r.get("concurrents_nommes", "") for r in mes])[:5],
            "sources_top": compter([r.get("sources", "") for r in mes])[:8],
            "leads_estimes": round(est, 2), "valeur_estimee": round(valeur),
            "formulaires": g.get("formulaire", 0), "rdv": g.get("rdv", 0), "appels": g.get("appel", 0),
            "leads_ia_ga4": (g.get("par_source") or {}).get("ia", 0),
            "leads_crm": len(crm_p), "signes": len(signes),
            "ca_signe": round(sum(nombre(c.get("montant")) for c in signes)),
        }
        ligne["leads_reels"] = max(ligne["formulaires"] + ligne["rdv"] + ligne["appels"], ligne["leads_crm"])
        ligne["action"] = action(ligne)
        out.append(ligne)
    return out


def _liste(ids: list[str], n: int = 8) -> str:
    return ", ".join(ids[:n]) + (f" et {len(ids) - n} autres" if len(ids) > n else "")


MOTS_VIDES = set("le la les un une des de du d l à a au aux en et ou pour par sur avec dans que qui quoi quel quelle "
                 "quels quelles comment pourquoi est ce cette ces mon ma mes son sa ses notre nos votre vos il elle on "
                 "je tu nous vous ils elles faire faut peut plus moins meilleur meilleure meilleurs the of to for in "
                 "and or is are what how best which".split())


def mots(texte: str) -> set[str]:
    return {m for m in re.findall(r"[a-zà-ÿ0-9]{3,}", (texte or "").lower()) if m not in MOTS_VIDES}


def proposer_liens(prompts: list[dict], carto_lignes: list[dict], seuil: float = 0.2) -> list[dict]:
    """Pour chaque prompt sans page : la ligne de cartographie la plus proche.

    Similarité pondérée par la rareté des mots (un nom propre compte plus que
    « conférence », présent partout). Propose seulement ; l'humain valide
    (pipeline.py relier --ecrire)."""
    import math
    pages = []
    for c in carto_lignes:
        if c.get("url"):
            mc = mots(" ".join([c.get("mot_cle_principal", ""), c.get("mots_cles_secondaires", ""),
                                c.get("prompt_principal", ""), c.get("cluster", ""), c.get("url", "")]))
            if mc:
                pages.append((c, mc))
    if not pages:
        return []
    df: dict[str, int] = {}
    for _, mc in pages:
        for m in mc:
            df[m] = df.get(m, 0) + 1
    poids = lambda m: math.log((len(pages) + 1) / (df.get(m, 0) + 0.5))
    out = []
    for p in prompts:
        if p.get("page_cible"):
            continue
        mp = mots(p.get("prompt", "")) | mots(p.get("silo", "")) | mots(p.get("cluster", ""))
        meilleur, score = None, 0.0
        for c, mc in pages:
            union = sum(poids(m) for m in mp | mc)
            s = sum(poids(m) for m in mp & mc) / union if union else 0.0
            if s > score:
                meilleur, score = c, s
        if meilleur and score >= seuil:
            out.append({"id": p.get("id", ""), "prompt": p.get("prompt", ""), "page_cible": chemin(meilleur["url"]),
                        "mot_cle": meilleur.get("mot_cle_principal", ""), "cluster": meilleur.get("cluster", ""),
                        "score": round(score, 2)})
    return out


def manques(prompts: list[dict], lignes: list[dict], ga4: dict | None, crm_present: bool,
            releves_mois: list[dict]) -> list[str]:
    m = []
    valides = [p for p in prompts if p.get("statut") == "valide"]
    if len(valides) < PROMPTS_MIN:
        m.append(f"{len(valides)} prompt(s) validé(s) sur {PROMPTS_MIN} minimum (20 à 30 conseillés) : "
                 "compléter recherche/prompts-suivi.csv puis faire valider.")
    sans_page = [l["id"] for l in lignes if not l["page"]]
    if sans_page:
        m.append(f"{len(sans_page)} prompt(s) sans page cible : {_liste(sans_page)} (pipeline.py relier propose les liens).")
    sans_mc = [l["id"] for l in lignes if not l["mot_cle_principal"]]
    if sans_mc:
        m.append(f"{len(sans_mc)} sans mot-clé principal : {_liste(sans_mc)} (renseigner mot_cle ou la cartographie).")
    sans_fo = [l["id"] for l in lignes if not l["fan_out"]]
    if sans_fo:
        m.append(f"{len(sans_fo)} sans fan-out : {_liste(sans_fo)} (suivi.py prompts : ChatGPT, Gemini et Claude livrent "
                 "leurs sous-requêtes).")
    if not releves_mois:
        m.append("Aucun relevé IA ce mois-ci : suivi.py prompts --repetitions 3.")
    elif not any(r.get("essai") and r.get("essai") != "1" for r in releves_mois):
        m.append("Un seul essai par prompt : relancer avec --repetitions 3 (un essai isolé est du bruit).")
    if ga4 is None:
        m.append("Pas de données GA4 du mois : ga4.py mensuel (GA4_PROPERTY_ID ou mesure.ga4_propriete).")
    else:
        for f in ga4.get("familles_sans_evenement", []):
            m.append(f"GA4 ne mesure aucun événement « {f} » : marquer le site (GTM) ou déclarer le vrai nom "
                     f"dans mesure.evenements_{f}.")
    if not crm_present:
        m.append("Pas de donnees/leads.csv : sans lui, ni rendez-vous honorés, ni signatures, ni chiffre d'affaires. "
                 "Ajouter au formulaire le champ « Comment nous avez-vous connus ? ».")
    if not lire_valeur("mesure.panier_moyen"):
        m.append("mesure.panier_moyen absent de la config : la valeur estimée reste à 0.")
    return m


def tendance(historique: list[dict]) -> dict[str, dict[str, float]]:
    """Présence par mois et par moteur, sur tout l'historique."""
    par: dict[tuple, list] = {}
    for r in historique:
        par.setdefault((r.get("mois", ""), r.get("moteur", "")), []).append(
            vrai(r.get("nomme")) or vrai(r.get("cite")))
    out: dict[str, dict[str, float]] = {}
    for (mois, moteur), v in sorted(par.items()):
        out.setdefault(mois, {})[moteur] = sum(v) / len(v)
    return out


# ─── Fichiers ─────────────────────────────────────────────────────

def lire_csv(f: Path) -> list[dict]:
    if not f.is_file():
        return []
    with f.open(encoding="utf-8-sig", newline="") as h:
        return [{k: (v or "") for k, v in l.items() if k} for l in csv.DictReader(h)]


def lire_json(f: Path) -> dict | None:
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def mois_defaut() -> str:
    return (dt.date.today().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")


def charger(racine: Path, mois: str) -> dict:
    prompts = lire_csv(racine / "recherche" / "prompts-suivi.csv")
    historique = lire_csv(racine / "donnees" / "suivi-prompts.csv")
    crm_f = racine / "donnees" / "leads.csv"
    crm = [c for c in lire_csv(crm_f) if (c.get("date") or "").startswith(mois)]
    return {
        "prompts": prompts,
        "valides": [p for p in prompts if p.get("statut") == "valide"] or [p for p in prompts if p.get("statut") != "refuse"],
        "carto": lire_csv(racine / "memoire" / "cartographie.csv"),
        "historique": historique,
        "releves": [r for r in historique if r.get("mois") == mois],
        "ga4": lire_json(racine / "donnees" / f"ga4-{mois}.json"),
        "gsc": lire_json(racine / "donnees" / f"gsc-segments-{mois}.json"),
        "crm": crm, "crm_present": crm_f.is_file(),
    }


def construire(racine: Path, mois: str) -> dict:
    d = charger(racine, mois)
    h = hypotheses()
    lignes = joindre(d["valides"], d["carto"], d["releves"], d["ga4"], d["crm"], h)
    pres = presence(d["releves"])
    tous_concurrents = compter([r.get("concurrents_nommes", "") for r in d["releves"]])
    nb = max(1, len(d["releves"]))
    resultat = {
        "mois": mois, "site": lire_valeur("projet.domaine"), "marque": lire_valeur("projet.nom"),
        "hypotheses": h, "lignes": lignes,
        "kpi": {
            "prompts": len(lignes), "releves": pres["n"], "presence": pres["presence"], "citation": pres["citation"],
            "par_moteur": pres["par_moteur"],
            "part_de_voix": [("marque", sum(vrai(r.get("nomme")) for r in d["releves"]) / nb)]
                            + [(c, n / nb) for c, n in tous_concurrents[:5]],
            "leads_estimes": round(sum(l["leads_estimes"] for l in lignes), 1),
            "valeur_estimee": sum(l["valeur_estimee"] for l in lignes),
            "leads_reels_pages_suivies": sum(l["leads_reels"] for l in lignes),
            "ca_signe": sum(l["ca_signe"] for l in lignes),
        },
        "leads_par_famille": (d["ga4"] or {}).get("leads_par_famille", {}),
        "sessions_par_famille": (d["ga4"] or {}).get("sessions_par_famille", {}),
        "crm": {s: sum(1 for c in d["crm"] if (c.get("statut") or "").lower() == s) for s in STATUTS_LEAD},
        "crm_par_source": dict(compter([c.get("source_declaree") or c.get("source", "") for c in d["crm"]])),
        "sources_citees": compter([r.get("sources", "") for r in d["releves"]])[:15],
        "tendance": tendance(d["historique"]),
        "gsc": d["gsc"],
        "manques": manques(d["prompts"], lignes, d["ga4"], d["crm_present"], d["releves"]),
    }
    return resultat


def ecrire_sorties(racine: Path, r: dict) -> tuple[Path, Path]:
    dossier = racine / "donnees"
    dossier.mkdir(parents=True, exist_ok=True)
    f_json = dossier / f"pipeline-{r['mois']}.json"
    f_json.write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    f_csv = dossier / f"pipeline-{r['mois']}.csv"
    champs = ["id", "prompt", "funnel", "cluster", "page", "mot_cle_principal", "mots_cles_secondaires", "fan_out",
              "fan_out_origine", "volume", "presence", "citation", "releves", "concurrents", "sources_top",
              "leads_estimes", "valeur_estimee", "formulaires", "rdv", "appels", "leads_ia_ga4", "leads_crm",
              "signes", "ca_signe", "action"]
    with f_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, extrasaction="ignore")
        w.writeheader()
        for l in r["lignes"]:
            w.writerow({**l, "fan_out": " | ".join(l["fan_out"]),
                        "concurrents": ", ".join(c for c, _ in l["concurrents"]),
                        "sources_top": ", ".join(s for s, _ in l["sources_top"]),
                        "presence": "" if l["presence"] is None else round(l["presence"], 2),
                        "citation": "" if l["citation"] is None else round(l["citation"], 2)})
    return f_json, f_csv


# ─── Tableau de bord HTML autonome ────────────────────────────────

def _pct(v) -> str:
    return "—" if v is None else f"{v * 100:.0f} %"


def _e(v) -> str:
    return html.escape(str(v))


def _courbe(tend: dict[str, dict[str, float]]) -> str:
    """Présence par moteur dans le temps : une ligne par moteur, couleur fixe par moteur."""
    mois = sorted(tend)[-12:]
    moteurs = [m for m in MOTEURS_ORDRE if any(m in tend[x] for x in mois)]
    if len(mois) < 2 or not moteurs:
        return '<p class="vide">La courbe apparaît dès le deuxième mois de relevés.</p>'
    L, H, g, d, hb, bb = 1100, 280, 48, 110, 14, 30
    x = lambda i: g + i * (L - g - d) / (len(mois) - 1)
    y = lambda v: hb + (1 - v) * (H - hb - bb)
    svg = [f'<svg viewBox="0 0 {L} {H}" role="img" aria-label="Présence par moteur, par mois">']
    for v in (0, .25, .5, .75, 1):
        svg.append(f'<line class="grille" x1="{g}" x2="{L - d}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text class="axe" x="{g - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{int(v * 100)} %</text>')
    for i, m in enumerate(mois):
        svg.append(f'<text class="axe" x="{x(i):.1f}" y="{H - 8}" text-anchor="middle">{m[2:]}</text>')
    fins = []
    for k, mo in enumerate(moteurs):
        pts = [(x(i), y(tend[m][mo]), m, tend[m][mo]) for i, m in enumerate(mois) if mo in tend[m]]
        svg.append(f'<polyline class="s{k + 1}" fill="none" stroke-width="2" points="'
                   + " ".join(f"{a:.1f},{b:.1f}" for a, b, _, _ in pts) + '"/>')
        for a, b, m, v in pts:
            svg.append(f'<circle class="p{k + 1}" cx="{a:.1f}" cy="{b:.1f}" r="4"><title>{NOMS_MOTEURS[mo]} · {m} · '
                       f'{v * 100:.0f} %</title></circle>')
        fins.append([pts[-1][1], NOMS_MOTEURS[mo], k + 1, pts[-1][0]])
    fins.sort()
    for i in range(1, len(fins)):                      # écarter les étiquettes qui se chevauchent
        if abs(fins[i][3] - fins[i - 1][3]) < 1:
            fins[i][0] = max(fins[i][0], fins[i - 1][0] + 15)
    for b, nom, k, xf in fins:                         # au bout de SA ligne, même si elle s'arrête plus tôt
        svg.append(f'<text class="etiquette t{k}" x="{xf + 10:.1f}" y="{b + 4:.1f}">{nom}</text>')
    svg.append("</svg>")
    legende = "".join(f'<span><i class="c{k + 1}"></i>{NOMS_MOTEURS[m]}</span>' for k, m in enumerate(moteurs))
    return f'<div class="legende">{legende}</div>' + "".join(svg)


def _barres(paires: list[tuple[str, float]], format_=lambda v: f"{v:.0f}") -> str:
    if not paires:
        return '<p class="vide">Pas encore de données.</p>'
    hi = max(v for _, v in paires) or 1
    return '<div class="barres">' + "".join(
        f'<div class="barre" title="{_e(k)} : {format_(v)}"><span class="nom">{_e(k)}</span>'
        f'<span class="piste"><span class="rempli" style="width:{max(2, 100 * v / hi):.1f}%"></span></span>'
        f'<span class="val">{format_(v)}</span></div>' for k, v in paires) + "</div>"


def tableau_html(r: dict) -> str:
    k = r["kpi"]
    h = r["hypotheses"]
    moteurs = [m for m in MOTEURS_ORDRE if m in k["par_moteur"]]
    leads_fam = r["leads_par_famille"]
    total_leads = {f: v.get("formulaire", 0) + v.get("rdv", 0) + v.get("appel", 0) for f, v in leads_fam.items()}
    lignes_html = []
    for l in sorted(r["lignes"], key=lambda l: (-(l["valeur_estimee"] or 0), -(l["leads_estimes"] or 0))):
        cell_m = "".join(f'<td class="num">{_pct(l["par_moteur"].get(m))}</td>' for m in moteurs)
        lignes_html.append(
            f'<tr><td>{_e(l["id"])}</td><td class="prompt">{_e(l["prompt"])}'
            f'<details><summary>chaîne</summary><dl>'
            f'<dt>Mot-clé</dt><dd>{_e(l["mot_cle_principal"] or "—")}</dd>'
            f'<dt>Secondaires</dt><dd>{_e(l["mots_cles_secondaires"] or "—")}</dd>'
            f'<dt>Fan-out ({_e(l["fan_out_origine"] or "aucun")})</dt><dd>{_e(" · ".join(l["fan_out"]) or "—")}</dd>'
            f'<dt>Concurrents nommés</dt><dd>{_e(", ".join(f"{c} ({n})" for c, n in l["concurrents"]) or "—")}</dd>'
            f'<dt>Sources citées</dt><dd>{_e(", ".join(f"{s} ({n})" for s, n in l["sources_top"]) or "—")}</dd>'
            f'</dl></details></td>'
            f'<td>{_e(l["funnel"])}</td><td>{_e(l["cluster"])}</td><td class="page">{_e(l["page"] or "—")}</td>'
            f'<td class="num">{_pct(l["presence"])}</td><td class="num">{_pct(l["citation"])}</td>{cell_m}'
            f'<td class="num">{l["leads_estimes"]:.1f}</td><td class="num">{l["leads_reels"]}</td>'
            f'<td class="num">{l["signes"]}</td><td class="action">{_e(l["action"])}</td></tr>')
    entete_m = "".join(f'<th class="num">{NOMS_MOTEURS[m]}</th>' for m in moteurs)
    gsc = r.get("gsc") or {}
    gsc_html = '<p class="vide">Lancer gsc.py segments --mois ' + _e(r["mois"]) + "</p>"
    if gsc.get("segments"):
        tot = (gsc.get("total") or {}).get("impressions") or 1
        rows = "".join(
            f'<tr><td>{_e(n)}</td><td class="num">{(s.get("total") or {}).get("clicks", 0):,.0f}</td>'
            f'<td class="num">{(s.get("total") or {}).get("impressions", 0):,.0f}</td>'
            f'<td class="num">{100 * (s.get("total") or {}).get("impressions", 0) / tot:.1f} %</td></tr>'
            for n, s in gsc["segments"].items() if "erreur" not in s)
        ia = gsc.get("ia_generative") or {}
        ia_txt = (f'IA générative (AI Overviews + AI Mode) : {(ia.get("total") or {}).get("clicks", 0):,.0f} clics, '
                  f'{(ia.get("total") or {}).get("impressions", 0):,.0f} impressions'
                  if ia.get("total") else "IA générative : " + _e(ia.get("erreur", "non disponible"))[:140])
        gsc_html = (f'<table><thead><tr><th>Segment</th><th class="num">Clics</th><th class="num">Impressions</th>'
                    f'<th class="num">Part</th></tr></thead><tbody>{rows}</tbody></table><p class="note">{ia_txt}</p>')
    sov = [(("Vous" if n == "marque" else n), v * 100) for n, v in k["part_de_voix"]]
    manques = "".join(f"<li>{_e(m)}</li>" for m in r["manques"]) or "<li>Rien : la chaîne est complète.</li>"
    crm = r["crm"]
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Suivi SEO et IA {_e(r["mois"])}</title>
<style>
:root{{--surface:#ffffff;--fond:#f6f6f4;--texte:#191919;--texte2:#666666;--bord:#e2e2e0;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--seq:#257de0;--bon:#008a17;--alerte:#c0392b}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--surface:#191919;--fond:#111111;--texte:#efefef;
--texte2:#9c9c9c;--bord:#2e2e2e;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--seq:#338ced;--bon:#0aac23;--alerte:#eb6263}}}}
:root[data-theme="dark"]{{--surface:#191919;--fond:#111111;--texte:#efefef;--texte2:#9c9c9c;--bord:#2e2e2e;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--seq:#338ced;--bon:#0aac23;--alerte:#eb6263}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--fond);color:var(--texte);
font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:24px;margin:0 0 4px}}
h2{{font-size:17px;margin:32px 0 12px}}.sous{{color:var(--texte2);margin:0 0 20px}}
.tuiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}}
.tuile{{background:var(--surface);border:1px solid var(--bord);border-radius:10px;padding:14px}}
.tuile b{{display:block;font-size:26px;font-variant-numeric:tabular-nums}}.tuile span{{color:var(--texte2);font-size:13px}}
.carte{{background:var(--surface);border:1px solid var(--bord);border-radius:10px;padding:16px;overflow-x:auto}}
.grille2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}}
svg{{width:100%;height:auto;display:block}}.grille{{stroke:var(--bord);stroke-width:1}}
.axe{{fill:var(--texte2);font-size:11px}}.etiquette{{fill:var(--texte);font-size:12px}}
.s1{{stroke:var(--s1)}}.s2{{stroke:var(--s2)}}.s3{{stroke:var(--s3)}}.s4{{stroke:var(--s4)}}
.p1{{fill:var(--s1)}}.p2{{fill:var(--s2)}}.p3{{fill:var(--s3)}}.p4{{fill:var(--s4)}}
circle{{stroke:var(--surface);stroke-width:2}}circle:hover{{r:6}}
.legende{{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--texte2);margin-bottom:8px}}
.legende i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}}
.c1{{background:var(--s1)}}.c2{{background:var(--s2)}}.c3{{background:var(--s3)}}.c4{{background:var(--s4)}}
.barres{{display:grid;gap:6px}}.barre{{display:grid;grid-template-columns:minmax(90px,170px) 1fr 56px;gap:8px;align-items:center;font-size:13px}}
.nom{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.piste{{background:var(--fond);border-radius:4px;height:12px}}
.rempli{{display:block;height:12px;background:var(--seq);border-radius:0 4px 4px 0}}.val{{text-align:right;font-variant-numeric:tabular-nums}}
table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:8px 6px;border-bottom:1px solid var(--bord);text-align:left;vertical-align:top}}
th{{color:var(--texte2);font-weight:600;position:sticky;top:0;background:var(--surface)}}.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.prompt{{min-width:240px}}.page{{min-width:140px;max-width:200px;overflow-wrap:anywhere;color:var(--texte2)}}.action{{min-width:220px}}
details summary{{cursor:pointer;color:var(--texte2);font-size:12px}}dl{{margin:6px 0 0;font-size:12px}}dt{{color:var(--texte2)}}dd{{margin:0 0 4px}}
.vide,.note{{color:var(--texte2);font-size:13px}}ul.manques li{{margin:4px 0}}
</style></head><body><main>
<h1>Suivi SEO et IA · {_e(r["marque"] or r["site"])}</h1>
<p class="sous">{_e(r["site"])} · mois {_e(r["mois"])} · {k["prompts"]} prompts · {k["releves"]} relevés IA</p>
<div class="tuiles">
<div class="tuile"><b>{_pct(k["presence"])}</b><span>présence IA (nommé ou cité)</span></div>
<div class="tuile"><b>{_pct(k["citation"])}</b><span>citation (site en source)</span></div>
<div class="tuile"><b>{sum(total_leads.values())}</b><span>demandes GA4 du mois</span></div>
<div class="tuile"><b>{total_leads.get("ia", 0)}</b><span>dont venues d'une IA</span></div>
<div class="tuile"><b>{crm.get("rdv", 0)} / {crm.get("signe", 0)}</b><span>RDV / signés (CRM)</span></div>
<div class="tuile"><b>{k["valeur_estimee"]:,.0f}</b><span>valeur estimée des pages suivies</span></div>
</div>
<h2>Présence par moteur, mois après mois</h2><div class="carte">{_courbe(r["tendance"])}</div>
<div class="grille2">
<div><h2>Part de voix ce mois-ci</h2><div class="carte">{_barres(sov, lambda v: f"{v:.0f} %")}</div></div>
<div><h2>Domaines cités par les IA (où agir hors site)</h2><div class="carte">{_barres(r["sources_citees"][:10])}</div></div>
<div><h2>Demandes par source (GA4)</h2><div class="carte">{_barres([(FAMILLES.get(f, f), v) for f, v in sorted(total_leads.items(), key=lambda x: -x[1])])}</div></div>
<div><h2>Requêtes Search Console par segment</h2><div class="carte">{gsc_html}</div></div>
</div>
<h2>Chaque prompt, de la requête au chiffre d'affaires</h2>
<div class="carte"><table><thead><tr><th>Id</th><th>Prompt</th><th>Funnel</th><th>Cluster</th><th>Page</th>
<th class="num">Présence</th><th class="num">Citation</th>{entete_m}<th class="num">Leads est.</th>
<th class="num">Leads réels</th><th class="num">Signés</th><th>Action du mois</th></tr></thead>
<tbody>{"".join(lignes_html)}</tbody></table></div>
<h2>Ce qui manque pour que la chaîne soit complète</h2><div class="carte"><ul class="manques">{manques}</ul></div>
<p class="note">Estimation : volume × CTR {h["ctr_attendu"] * 100:.1f} % × conversion {h["taux_conversion"] * 100:.1f} %
× signature {h["taux_signature"] * 100:.0f} % × panier {h["panier_moyen"]:,.0f}. Elle sert à trier, pas à promettre.
Présence lue au niveau du cluster et du site : un prompt seul varie d'un essai à l'autre.</p>
</main></body></html>"""


# ─── Commandes ────────────────────────────────────────────────────

def cmd_verifier(a) -> int:
    r = construire(racine_projet(), a.mois)
    for m in r["manques"]:
        print(f"  ⚠ {m}")
    if not r["manques"]:
        print("  ✓ Chaîne complète : prompts, pages, mots-clés, fan-out, relevés, GA4, CRM.")
    return 1 if r["manques"] else 0


def cmd_relier(a) -> int:
    racine = racine_projet()
    f = racine / "recherche" / "prompts-suivi.csv"
    prompts = lire_csv(f)
    props = proposer_liens(prompts, lire_csv(racine / "memoire" / "cartographie.csv"), a.seuil)
    if not props:
        print("  Aucune proposition (pas de cartographie, ou aucun prompt assez proche d'une page).")
        return 0
    for x in props:
        print(f"  {x['id']:<5} {x['score']:.2f}  {x['page_cible']:<45} ← {x['prompt'][:60]}")
    if not a.ecrire:
        print(f"\n  {len(props)} proposition(s). Relire, puis relancer avec --ecrire pour les inscrire "
              "(seules les cases vides sont remplies).")
        return 0
    from suivi import CHAMPS_PROMPTS
    par_id = {x["id"]: x for x in props}
    for p in prompts:
        x = par_id.get(p.get("id"))
        if x:
            for k in ("page_cible", "mot_cle", "cluster"):
                if not p.get(k):
                    p[k] = x[k]
    champs = list(dict.fromkeys(list(prompts[0].keys()) + CHAMPS_PROMPTS))
    with f.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=champs, extrasaction="ignore")
        w.writeheader()
        w.writerows(prompts)
    print(f"  ✓ {len(props)} lien(s) inscrit(s) dans {f}")
    return 0


def cmd_construire(a) -> int:
    racine = racine_projet()
    r = construire(racine, a.mois)
    if not r["lignes"]:
        print("  Aucun prompt dans recherche/prompts-suivi.csv : lancez suivi.py proposer puis faites valider.")
        return 1
    fj, fc = ecrire_sorties(racine, r)
    k = r["kpi"]
    print(f"  {k['prompts']} prompts · présence {_pct(k['presence'])} · citation {_pct(k['citation'])} · "
          f"leads estimés {k['leads_estimes']} · réels (pages suivies) {k['leads_reels_pages_suivies']}")
    for l in r["lignes"][:12]:
        print(f"  {l['id']:<5} {_pct(l['presence']):>5}  {l['action'][:90]}")
    print(f"  ✓ {fc}\n  ✓ {fj}")
    if r["manques"]:
        print(f"  {len(r['manques'])} manque(s) : pipeline.py verifier")
    return 0


def cmd_tableau(a) -> int:
    racine = racine_projet()
    r = construire(racine, a.mois)
    ecrire_sorties(racine, r)
    dossier = racine / (lire_valeur("sorties.dossier", "./seo-output").lstrip("./") or "seo-output")
    dossier.mkdir(parents=True, exist_ok=True)
    f = dossier / f"tableau-de-bord-{a.mois}.html"
    f.write_text(tableau_html(r), encoding="utf-8")
    print(f"  ✓ {f}")
    return 0


def main() -> int:
    charger_env()
    ap = argparse.ArgumentParser(description="Prompt → fan-out → mots-clés → cluster → page → leads → valeur")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nom, f in (("verifier", cmd_verifier), ("construire", cmd_construire), ("tableau", cmd_tableau)):
        p = sub.add_parser(nom)
        p.add_argument("--mois", default=mois_defaut())
        p.set_defaults(f=f)
    p = sub.add_parser("relier", help="proposer page, mot-clé et cluster des prompts sans page (cartographie)")
    p.add_argument("--seuil", type=float, default=0.25)
    p.add_argument("--ecrire", action="store_true", help="inscrire les propositions dans les cases vides")
    p.set_defaults(f=cmd_relier)
    a = ap.parse_args()
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
