#!/usr/bin/env python3
"""Hors-site : entrer dans les pages que les IA lisent avant de recommander.

Les moteurs IA nomment un prestataire ou un logiciel d'après ce que les autres écrivent de lui :
comparatifs, classements « les meilleurs… », sites d'avis, médias, forums. Le relevé mensuel des
prompts (`suivi.py prompts`) enregistre les pages qu'ils ont lues. Ce script en tire le travail
hors-site, de la carte des sources jusqu'au lien obtenu.

    python3 hors_site.py carte [--mois AAAA-MM]        # qui les IA lisent, par type de source
    python3 hors_site.py cibles [--serp "meilleur logiciel X" …]   # pages à viser, notées
    python3 hors_site.py qualifier [--max 10]          # lit chaque page : déjà présents ? contact ?
    python3 hors_site.py instantly --campagne "nom" [--creer]       # campagne en BROUILLON, jamais lancée
    python3 hors_site.py suivi                         # lien ou mention obtenus, perdus

Fichiers :
- recherche/hors-site/carte.csv et rapports/hors-site-AAAA-MM.md : la carte des sources ;
- recherche/hors-site/cibles.csv : une ligne par page visée, avec son statut
  (a_qualifier → qualifiee → prete → en_campagne → obtenue | refusee | perdue | sans_contact | deja_present).
  On ajoute des lignes, on n'en retire jamais : une page refusée n'est pas reproposée ;
- donnees/prive/contacts-hors-site.csv : les adresses trouvées, HORS du dépôt (ce dossier porte son
  propre .gitignore). Aucune donnée personnelle dans cibles.csv.

L'accroche de chaque page (colonne « accroche » : ce que la page dit, ce qui lui manque, ce qu'on
apporte) est écrite par l'agent après lecture, pas par le script. Une ligne passe à « prete » quand
l'accroche est écrite et le contact connu.

L'envoi n'est jamais fait ici : `instantly --creer` crée la campagne en brouillon, depuis les boîtes
d'envoi dédiées listées dans `hors_site.boites_envoi` (jamais l'adresse principale). Le lancement est
un geste humain dans Instantly, ou `--activer` quand la config met `autonomie.hors_site: auto`.
Sans dépendance.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import charger_env, lire_liste, lire_valeur, racine_projet  # noqa: E402

CHAMPS_CARTE = ["domaine", "type", "lectures", "prompts", "moteurs", "nous_nommes", "concurrents_nommes",
                "exemple_page"]
CHAMPS_CIBLES = ["url", "domaine", "type", "score", "lectures", "prompts", "concurrents_nommes", "nous_present",
                 "contact", "accroche", "statut", "campagne", "ajoute_le", "maj_le", "note"]
STATUTS_FINAUX = {"obtenue", "refusee", "deja_present"}

TYPES_DOMAINE = [
    ("avis", r"(^|\.)(g2|capterra|getapp|trustpilot|appvizer|sitejabber|softwareadvice|trustradius|avis-verifies|"
             r"yelp|pagesjaunes|clutch|sortlist|goodfirms)\."),
    ("forum", r"(^|\.)(reddit|quora|stackexchange|stackoverflow|lesnumeriques|commentcamarche|01net)\."),
    ("video", r"(^|\.)(youtube|youtu|vimeo|dailymotion)\."),
    ("encyclopedie", r"(^|\.)(wikipedia|wikidata|wikiwand)\."),
    ("social", r"(^|\.)(linkedin|x|twitter|facebook|instagram|medium|substack)\."),
    ("officiel", r"(\.gouv\.fr|\.gouv|europa\.eu|\.gov|service-public\.fr|bpifrance\.fr|cnil\.fr|urssaf\.fr)$"),
]
MARQUEURS_LISTE = re.compile(
    r"(meilleur|top-?\d|classement|comparatif|comparaison|alternative|\bvs\b|-vs-|versus|best-|/best|ranking|"
    r"selection|sélection|guide-d-?achat|avis)", re.I)
POIDS_FUNNEL = {"TOFU": 1, "MOFU": 2, "BOFU": 3}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAILS_EXCLUS = re.compile(r"(\.(png|jpe?g|gif|webp|svg)$|example\.|sentry|wixpress|@2x|noreply|no-reply)", re.I)


# ─── Fonctions pures (testées) ────────────────────────────────────

def domaine(url: str) -> str:
    hote = urllib.parse.urlparse(url if "//" in url else f"https://{url}").netloc.lower()
    return hote.split(":")[0].removeprefix("www.")


def type_source(dom: str, url: str = "", nous: str = "", concurrents: list[str] | None = None) -> str:
    """Le type d'une source lue par les IA : nous, concurrent, avis, forum, liste (classement, comparatif)…"""
    dom = dom.lower()
    if nous and (dom == nous or dom.endswith("." + nous)):
        return "nous"
    for c in concurrents or []:
        racine = re.sub(r"[^a-z0-9]", "", c.lower())
        if racine and len(racine) > 3 and racine in re.sub(r"[^a-z0-9]", "", dom.split(".")[0]):
            return "concurrent"
    for nom, motif in TYPES_DOMAINE:
        if re.search(motif, dom):
            return nom
    if url and MARQUEURS_LISTE.search(urllib.parse.urlparse(url).path):
        return "liste"
    return "media"


def lignes_releve(releve: list[dict], mois: str = "") -> list[dict]:
    """Le dernier mois du relevé (ou celui demandé)."""
    if not releve:
        return []
    mois = mois or max(r.get("mois", "") for r in releve)
    return [r for r in releve if r.get("mois") == mois]


def carte(releve: list[dict], nous: str, concurrents: list[str]) -> list[dict]:
    """Une ligne par domaine lu : combien de lectures, sur combien de prompts et de moteurs, et si la
    réponse qui l'a lu nous nommait."""
    acc = defaultdict(lambda: {"lectures": 0, "prompts": set(), "moteurs": set(), "nous": 0, "conc": set(),
                               "pages": []})
    for r in releve:
        pages = [p.strip() for p in (r.get("pages") or "").split("|") if p.strip()]
        doms = [d.strip() for d in (r.get("sources") or "").split(",") if d.strip()]
        for d in dict.fromkeys(doms + [domaine(p) for p in pages]):
            a = acc[d]
            a["lectures"] += 1
            a["prompts"].add(r.get("id", ""))
            a["moteurs"].add(r.get("moteur", ""))
            a["nous"] += str(r.get("nomme")).lower() == "true"
            a["conc"].update(c.strip() for c in (r.get("concurrents_nommes") or "").split(",") if c.strip())
            a["pages"] += [p for p in pages if domaine(p) == d and p not in a["pages"]]
    sortie = []
    for d, a in acc.items():
        page = next((p for p in a["pages"] if MARQUEURS_LISTE.search(p)), a["pages"][0] if a["pages"] else "")
        sortie.append({"domaine": d, "type": type_source(d, page, nous, concurrents), "lectures": a["lectures"],
                       "prompts": len(a["prompts"]), "moteurs": ", ".join(sorted(m for m in a["moteurs"] if m)),
                       "nous_nommes": a["nous"], "concurrents_nommes": ", ".join(sorted(a["conc"])),
                       "exemple_page": page})
    return sorted(sortie, key=lambda x: (-x["lectures"], x["domaine"]))


def cibles_depuis_releve(releve: list[dict], nous: str, concurrents: list[str], funnel: dict | None = None) -> list[dict]:
    """Les pages à viser : lues par une IA dans une réponse qui ne nous nommait pas, hors nos pages,
    celles des concurrents et les sources officielles. Score = lectures pondérées par l'étape du funnel,
    doublé quand la réponse nommait un concurrent (la place est prise par un autre), +50 % pour une liste."""
    acc = defaultdict(lambda: {"score": 0.0, "lectures": 0, "prompts": set(), "conc": set()})
    for r in releve:
        if str(r.get("nomme")).lower() == "true":
            continue
        poids = POIDS_FUNNEL.get((r.get("funnel") or "").upper(), 1)
        conc = [c.strip() for c in (r.get("concurrents_nommes") or "").split(",") if c.strip()]
        for url in dict.fromkeys(p.strip() for p in (r.get("pages") or "").split("|") if p.strip()):
            a = acc[url.split("#")[0]]
            a["score"] += poids * (2 if conc else 1)
            a["lectures"] += 1
            a["prompts"].add(r.get("id", ""))
            a["conc"].update(conc)
    sortie = []
    for url, a in acc.items():
        t = type_source(domaine(url), url, nous, concurrents)
        if t in {"nous", "concurrent", "officiel", "encyclopedie", "social"}:
            continue
        score = a["score"] * (1.5 if t == "liste" else 1)
        sortie.append({"url": url, "domaine": domaine(url), "type": t, "score": round(score, 1),
                       "lectures": a["lectures"], "prompts": ", ".join(sorted(a["prompts"])),
                       "concurrents_nommes": ", ".join(sorted(a["conc"]))})
    return sorted(sortie, key=lambda x: -x["score"])


def fusionner_cibles(existantes: list[dict], nouvelles: list[dict], jour: str) -> list[dict]:
    """Ajoute les nouvelles pages, met à jour score et lectures des pages connues, ne touche jamais au
    statut, au contact ni à l'accroche d'une ligne existante."""
    index = {c["url"]: c for c in existantes}
    for n in nouvelles:
        if n["url"] in index:
            c = index[n["url"]]
            if c.get("statut") not in STATUTS_FINAUX:
                for k in ("score", "lectures", "prompts", "concurrents_nommes", "type"):
                    c[k] = n.get(k, c.get(k, ""))
                c["maj_le"] = jour
        else:
            ligne = {k: "" for k in CHAMPS_CIBLES}
            ligne.update(n)
            ligne.update({"statut": "a_qualifier", "ajoute_le": jour, "maj_le": jour})
            index[n["url"]] = ligne
    return sorted(index.values(), key=lambda c: (c.get("statut") in STATUTS_FINAUX, -float(c.get("score") or 0)))


def analyser_page(texte: str, marque: str, nous: str, concurrents: list[str]) -> dict:
    """Ce qu'une page dit déjà : sommes-nous présents, quels concurrents, combien d'éléments listés,
    quelles adresses de contact."""
    bas = (texte or "").lower()
    alias = [a for a in {marque.lower().strip(), nous.lower().strip()} if a]
    present = any(a in bas for a in alias)
    conc = [c for c in concurrents if c.strip() and c.lower() in bas]
    emails = sorted({e.lower() for e in EMAIL.findall(texte or "") if not EMAILS_EXCLUS.search(e)})
    titres = re.findall(r"(?m)^#{2,3}\s*\d+[\.\)]\s", texte or "")
    return {"nous_present": present, "concurrents": conc, "emails": emails, "elements": len(titres)}


def pages_contact(url: str, texte: str) -> list[str]:
    """Où chercher une adresse quand la page n'en donne pas : liens « contact », « mentions
    légales », « à propos », « auteur » trouvés dans la page, puis chemins usuels du même site."""
    base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
    liens = re.findall(r"""(?:href=["']|\]\()([^"')\s]+)""", texte or "")
    vus = []
    for l in liens:
        complet = urllib.parse.urljoin(url, l)
        if domaine(complet) == domaine(url) and re.search(r"contact|mentions|a-propos|about|auteur|author|equipe|team",
                                                         complet, re.I) and complet not in vus:
            vus.append(complet)
    for chemin in ("/contact/", "/mentions-legales/", "/a-propos/", "/contact"):
        if base + chemin not in vus:
            vus.append(base + chemin)
    return vus[:6]


def _score(c: dict) -> float:
    try:
        return float(c.get("score") or 0)
    except ValueError:
        return 0.0


def leads_instantly(cibles: list[dict], contacts: dict[str, str]) -> list[dict]:
    """Les lignes prêtes (accroche écrite, contact connu) au format des leads Instantly.

    Un seul lead par e-mail : quand une même adresse couvre plusieurs pages, on garde la page au
    meilleur score. Les autres restent « prete » et serviront à la campagne suivante
    (voir `doublons_de_contact`).
    """
    meilleures: dict[str, dict] = {}
    for c in cibles:
        email = (contacts.get(c["url"]) or contacts.get(c["domaine"], "")).strip()
        if c.get("statut") != "prete" or not email or not c.get("accroche"):
            continue
        cle = email.lower()
        if cle not in meilleures or _score(c) > _score(meilleures[cle][1]):
            meilleures[cle] = (email, c)
    return [{"email": email, "company_name": c["domaine"], "website": c["url"],
             "personalization": c["accroche"],
             "custom_variables": {"page": c["url"], "accroche": c["accroche"]}}
            for email, c in meilleures.values()]


def doublons_de_contact(cibles: list[dict], contacts: dict[str, str], leads: list[dict]) -> dict[str, str]:
    """Pages prêtes écartées parce que leur contact a déjà un lead : url écartée → url gardée."""
    gardee = {l["email"].lower(): l["website"] for l in leads}
    ecartees = {}
    for c in cibles:
        email = (contacts.get(c["url"]) or contacts.get(c["domaine"], "")).strip().lower()
        if c.get("statut") == "prete" and c.get("accroche") and email in gardee and gardee[email] != c["url"]:
            ecartees[c["url"]] = gardee[email]
    return ecartees


# ─── Lecture des pages et API ─────────────────────────────────────

def lire_page(url: str) -> str:
    """Le texte d'une page : Firecrawl par l'API si une clé existe, sinon un simple GET."""
    script = Path(__file__).resolve().parent / "firecrawl.py"
    if any(k.startswith("FIRECRAWL_API_KEY") and os.environ.get(k) for k in os.environ):
        r = subprocess.run([sys.executable, str(script), "scrape", url], capture_output=True, text=True, timeout=180)
        if r.returncode == 0:
            try:
                d = json.loads(r.stdout)
                d = d.get("data", d)
                return (d.get("markdown") or "") + "\n" + json.dumps(d.get("metadata", {}), ensure_ascii=False)
            except ValueError:
                pass
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; decupler-seo)"})
    with urllib.request.urlopen(req, timeout=40) as rep:
        return rep.read(2_000_000).decode("utf-8", "ignore")


def instantly(methode: str, chemin: str, corps: dict | None = None) -> dict:
    cle = os.environ.get("INSTANTLY_API_KEY") or os.environ.get("INSTANTLY_API", "")
    if not cle:
        raise SystemExit("Clé Instantly absente (INSTANTLY_API_KEY ou INSTANTLY_API dans l'environnement).")
    req = urllib.request.Request(f"https://api.instantly.ai/api/v2/{chemin}", method=methode,
                                 data=json.dumps(corps).encode() if corps is not None else None,
                                 headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json",
                                          "User-Agent": "decupler-seo/3 (+hors_site.py)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Instantly a refusé ({e.code}) : {e.read()[:300].decode('utf-8', 'ignore')}")


SEQUENCE_DEFAUT = [
    {"delai": 0, "objet": "{{companyName}} : une précision pour votre page",
     "corps": "Bonjour,\n\n{{accroche}}\n\nSi c'est utile, je vous envoie un paragraphe prêt à insérer "
              "(qui nous sommes, pour qui, ce qui nous distingue, avec les chiffres vérifiables). "
              "Vous gardez la main sur le texte et sur la place.\n\n{{sendingAccountFirstName}}"},
    {"delai": 4, "objet": "", "corps": "Je me permets de remonter mon message : le paragraphe est prêt "
                                       "si vous mettez la page à jour ce trimestre.\n\n{{sendingAccountFirstName}}"},
]


def corps_campagne(nom: str, boites: list[str], plafond: int, sequence: list[dict]) -> dict:
    jours = {str(i): i in range(1, 6) for i in range(0, 7)}
    etapes = [{"type": "email", "delay": int(e.get("delai", 0)),
               "variants": [{"subject": e.get("objet", ""), "body": e.get("corps", "").replace("\n", "<br>")}]}
              for e in sequence]
    return {"name": nom, "email_list": boites, "daily_limit": plafond, "stop_on_reply": True, "text_only": True,
            "campaign_schedule": {"schedules": [{"name": "Jours ouvrés", "timing": {"from": "09:00", "to": "17:30"},
                                                 "days": jours,
                                                 # Instantly refuse « Europe/Paris » ; Belgrade est sur le même fuseau.
                                                 "timezone": "Europe/Belgrade"}]},
            "sequences": [{"steps": etapes}]}


# ─── Fichiers ─────────────────────────────────────────────────────

def lire(chemin: Path) -> list[dict]:
    if not chemin.exists():
        return []
    with chemin.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ecrire(chemin: Path, lignes: list[dict], champs: list[str]) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)


def dossier_prive(racine: Path) -> Path:
    d = racine / "donnees" / "prive"
    d.mkdir(parents=True, exist_ok=True)
    gi = d / ".gitignore"
    if not gi.exists():
        gi.write_text("*\n!.gitignore\n", encoding="utf-8")
    return d


def lire_contacts(racine: Path) -> dict[str, str]:
    return {c["cle"]: c["email"] for c in lire(dossier_prive(racine) / "contacts-hors-site.csv") if c.get("email")}


def identite():
    nous = domaine(lire_valeur("projet.domaine") or "")
    marque = lire_valeur("projet.nom") or nous.split(".")[0]
    return marque, nous, [c for c in lire_liste("projet.concurrents") if c.strip()]


# ─── Commandes ────────────────────────────────────────────────────

def cmd_carte(a, racine: Path) -> int:
    releve = lignes_releve(lire(racine / "donnees" / "suivi-prompts.csv"), a.mois)
    if not releve:
        print("  Aucun relevé de prompts : lancez d'abord suivi.py prompts.")
        return 1
    marque, nous, conc = identite()
    lignes = carte(releve, nous, conc)
    ecrire(racine / "recherche" / "hors-site" / "carte.csv", lignes, CHAMPS_CARTE)
    mois = releve[0].get("mois", "")
    par_type = defaultdict(int)
    for l in lignes:
        par_type[l["type"]] += l["lectures"]
    total = sum(par_type.values()) or 1
    md = [f"# Carte des sources lues par les IA, {mois}", "",
          f"{len(releve)} réponses relevées, {len(lignes)} domaines lus.", "",
          "| Type de source | Part des lectures | Levier |", "|---|---|---|"]
    leviers = {"liste": "entrer dans le classement ou le comparatif (hors_site.py cibles)",
               "media": "relations presse, tribune, données originales (seo-digital-pr)",
               "avis": "fiche et avis sur la plateforme", "forum": "présence utile dans les fils (seo-reddit-communautes)",
               "video": "vidéos et shorts sur les questions des acheteurs", "nous": "nos pages : garder à jour",
               "concurrent": "page comparative honnête sur notre site", "officiel": "citer et lier la source officielle",
               "encyclopedie": "Wikidata, et Wikipédia seulement si notoriété", "social": "LinkedIn et newsletter publiée sur le web"}
    for t, n in sorted(par_type.items(), key=lambda x: -x[1]):
        md.append(f"| {t} | {round(100 * n / total)} % | {leviers.get(t, '')} |")
    md += ["", "| Domaine | Type | Lectures | Prompts | Nous nommés | Concurrents nommés |", "|---|---|---|---|---|---|"]
    md += [f"| {l['domaine']} | {l['type']} | {l['lectures']} | {l['prompts']} | {l['nous_nommes']} | "
           f"{l['concurrents_nommes']} |" for l in lignes[:40]]
    sortie = racine / "rapports" / f"hors-site-{mois}.md"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"  {len(lignes)} domaines → recherche/hors-site/carte.csv, {sortie.relative_to(racine)}")
    for t, n in sorted(par_type.items(), key=lambda x: -x[1])[:6]:
        print(f"    {t:<13} {round(100 * n / total):>3} %")
    return 0


def cmd_cibles(a, racine: Path) -> int:
    marque, nous, conc = identite()
    releve = lignes_releve(lire(racine / "donnees" / "suivi-prompts.csv"), a.mois)
    nouvelles = cibles_depuis_releve(releve, nous, conc)
    for requete in a.serp or []:
        script = Path(__file__).resolve().parent / "firecrawl.py"
        r = subprocess.run([sys.executable, str(script), "search", requete, "--limite", "10", "--pays",
                            a.pays], capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            print(f"  ✗ recherche « {requete} » : {r.stderr.strip()[:120]}")
            continue
        d = json.loads(r.stdout).get("data", {})
        for i, it in enumerate((d.get("web") if isinstance(d, dict) else d) or [], 1):
            url = it.get("url", "")
            t = type_source(domaine(url), url, nous, conc)
            if url and t not in {"nous", "concurrent", "officiel", "social"}:
                nouvelles.append({"url": url, "domaine": domaine(url), "type": t, "score": round(11 - min(i, 10), 1),
                                  "lectures": 0, "prompts": f"serp:{requete}", "concurrents_nommes": ""})
    exclus_f = racine / "recherche" / "hors-site" / "exclus.txt"
    exclus = {l.strip().lower().removeprefix("www.") for l in (exclus_f.read_text(encoding="utf-8").splitlines()
              if exclus_f.exists() else []) if l.strip() and not l.startswith("#")}
    nouvelles = [n for n in nouvelles if not any(n["domaine"] == e or n["domaine"].endswith("." + e) for e in exclus)]
    if not nouvelles:
        print("  Aucune page à viser : pas de relevé avec URL (suivi.py prompts ≥ 3.24.3) ni de --serp.")
        return 1
    fichier = racine / "recherche" / "hors-site" / "cibles.csv"
    toutes = fusionner_cibles(lire(fichier), nouvelles, dt.date.today().isoformat())
    ecrire(fichier, toutes, CHAMPS_CIBLES)
    a_faire = [c for c in toutes if c["statut"] == "a_qualifier"]
    print(f"  {len(toutes)} pages suivies, {len(a_faire)} à qualifier → {fichier.relative_to(racine)}")
    for c in a_faire[:10]:
        print(f"    {c['score']:>5}  {c['type']:<8} {c['url'][:90]}")
    return 0


def cmd_qualifier(a, racine: Path) -> int:
    marque, nous, conc = identite()
    fichier = racine / "recherche" / "hors-site" / "cibles.csv"
    cibles = lire(fichier)
    contacts = lire(dossier_prive(racine) / "contacts-hors-site.csv")
    connus = {c["cle"] for c in contacts}
    faites = 0
    for c in cibles:
        a_voir = {"a_qualifier", "sans_contact"} if a.revoir else {"a_qualifier"}
        if c.get("statut") not in a_voir or faites >= a.max:
            continue
        faites += 1
        try:
            texte = lire_page(c["url"])
        except Exception as exc:
            c["note"] = f"page illisible : {str(exc)[:60]}"
            continue
        r = analyser_page(texte, marque, nous, conc)
        if not r["emails"] and not r["nous_present"]:
            for page in pages_contact(c["url"], texte):
                try:
                    req = urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0 (compatible; decupler-seo)"})
                    with urllib.request.urlopen(req, timeout=20) as rep:
                        trouve = analyser_page(rep.read(800_000).decode("utf-8", "ignore"), marque, nous, conc)["emails"]
                except Exception:
                    continue
                if trouve:
                    r["emails"] = trouve
                    break
        c["nous_present"] = "oui" if r["nous_present"] else "non"
        c["concurrents_nommes"] = ", ".join(r["concurrents"]) or c.get("concurrents_nommes", "")
        c["maj_le"] = dt.date.today().isoformat()
        if r["nous_present"]:
            c["statut"] = "deja_present"
        elif r["emails"]:
            c["contact"], c["statut"] = "oui", "qualifiee"
            if c["url"] not in connus:
                contacts.append({"cle": c["url"], "email": r["emails"][0], "source": "page"})
        else:
            c["contact"], c["statut"] = "non", "sans_contact"
            c["note"] = (c.get("note") or "") + " chercher la page contact ou l'auteur"
        print(f"  {c['statut']:<13} {c['url'][:90]}")
    ecrire(fichier, cibles, CHAMPS_CIBLES)
    ecrire(dossier_prive(racine) / "contacts-hors-site.csv", contacts, ["cle", "email", "source"])
    print(f"  {faites} page(s) lues. Écrivez l'accroche des lignes « qualifiee », puis passez-les à « prete ».")
    return 0


def cmd_instantly(a, racine: Path) -> int:
    fichier = racine / "recherche" / "hors-site" / "cibles.csv"
    cibles = lire(fichier)
    contacts = lire_contacts(racine)
    leads = leads_instantly(cibles, contacts)
    ecartees = doublons_de_contact(cibles, contacts, leads)
    boites = [b for b in lire_liste("hors_site.boites_envoi") if b.strip()]
    plafond = int(lire_valeur("hors_site.plafond_jour") or 20)
    seq_fichier = racine / "recherche" / "hors-site" / "sequence.json"
    sequence = json.loads(seq_fichier.read_text(encoding="utf-8")) if seq_fichier.exists() else SEQUENCE_DEFAUT
    print(f"  {len(leads)} contact(s) unique(s) ({len(leads) + len(ecartees)} page(s) prêtes, "
          f"{len(ecartees)} gardée(s) pour la campagne suivante : même contact) ; boîtes d'envoi : {len(boites)} ; plafond {plafond}/jour par boîte")
    if not leads:
        print("  Rien à envoyer : il faut des lignes « prete » (accroche écrite et contact connu).")
        return 1
    if not boites:
        print("  hors_site.boites_envoi est vide : listez les boîtes dédiées (jamais l'adresse principale).")
        return 1
    if not a.creer:
        print("  Simulation (ajoutez --creer pour créer la campagne en brouillon dans Instantly) :")
        for l in leads[:10]:
            print(f"    {l['company_name']:<28} {l['personalization'][:70]}")
        return 0
    camp = instantly("POST", "campaigns", corps_campagne(a.campagne, boites, plafond, sequence))
    cid = camp.get("id", "")
    for l in leads:
        instantly("POST", "leads", dict(l, campaign=cid))
    urls = {l["website"] for l in leads}
    for c in cibles:
        if c["url"] in urls:
            c["statut"], c["campagne"], c["maj_le"] = "en_campagne", a.campagne, dt.date.today().isoformat()
        elif c["url"] in ecartees:
            c["note"] = f"même contact que {ecartees[c['url']]}"
    ecrire(fichier, cibles, CHAMPS_CIBLES)
    print(f"  Campagne « {a.campagne} » créée EN BROUILLON ({cid}), {len(leads)} leads. Rien n'est parti.")
    if a.activer:
        if (lire_valeur("autonomie.hors_site") or "proposer").strip() != "auto":
            print("  --activer ignoré : autonomie.hors_site n'est pas « auto ». Lancement à faire dans Instantly.")
        else:
            instantly("POST", f"campaigns/{cid}/activate", {})
            print("  Campagne lancée (autonomie.hors_site: auto).")
    return 0


def cmd_suivi(a, racine: Path) -> int:
    marque, nous, conc = identite()
    fichier = racine / "recherche" / "hors-site" / "cibles.csv"
    cibles = lire(fichier)
    vues = 0
    for c in cibles:
        if c.get("statut") not in {"en_campagne", "obtenue"}:
            continue
        vues += 1
        try:
            present = analyser_page(lire_page(c["url"]), marque, nous, conc)["nous_present"]
        except Exception:
            continue
        avant = c["statut"]
        if present and avant != "obtenue":
            c["statut"], c["note"] = "obtenue", f"présents depuis le {dt.date.today().isoformat()}"
        elif not present and avant == "obtenue":
            c["statut"], c["note"] = "perdue", f"absents le {dt.date.today().isoformat()}"
        if c["statut"] != avant:
            c["maj_le"] = dt.date.today().isoformat()
            print(f"  {avant} → {c['statut']:<9} {c['url'][:90]}")
    ecrire(fichier, cibles, CHAMPS_CIBLES)
    obtenues = sum(c.get("statut") == "obtenue" for c in cibles)
    print(f"  {vues} page(s) revues ; {obtenues} présence(s) obtenue(s) au total.")
    return 0


def main(argv=None) -> int:
    charger_env()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("carte")
    c.add_argument("--mois", default="")
    c = sp.add_parser("cibles")
    c.add_argument("--mois", default="")
    c.add_argument("--serp", nargs="*", help="requêtes « meilleurs … » à ajouter depuis Google (Firecrawl)")
    c.add_argument("--pays", default="FR")
    c = sp.add_parser("qualifier")
    c.add_argument("--max", type=int, default=10)
    c.add_argument("--revoir", action="store_true", help="relire aussi les pages restées sans contact")
    c = sp.add_parser("instantly")
    c.add_argument("--campagne", required=True)
    c.add_argument("--creer", action="store_true")
    c.add_argument("--activer", action="store_true")
    sp.add_parser("suivi")
    a = p.parse_args(argv)
    racine = racine_projet()
    return {"carte": cmd_carte, "cibles": cmd_cibles, "qualifier": cmd_qualifier, "instantly": cmd_instantly,
            "suivi": cmd_suivi}[a.cmd](a, racine)


if __name__ == "__main__":
    sys.exit(main())
