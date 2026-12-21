#!/usr/bin/env python3
"""Hors-site : entrer dans les pages que les IA lisent avant de recommander.

Les moteurs IA nomment un prestataire ou un logiciel d'après ce que les autres écrivent de lui :
comparatifs, classements « les meilleurs… », sites d'avis, médias, forums. Le relevé mensuel des
prompts (`suivi.py prompts`) enregistre les pages qu'ils ont lues. Ce script en tire le travail
hors-site, de la carte des sources jusqu'au lien obtenu.

    python3 hors_site.py carte [--mois AAAA-MM]        # qui les IA lisent, par type de source
    python3 hors_site.py cibles [--serp "meilleur logiciel X" …]   # pages à viser, notées
    python3 hors_site.py qualifier [--max 10]          # lit chaque page : déjà présents ? contact ?
    python3 hors_site.py instantly --campagne "nom" [--type liste] [--creer]   # BROUILLON, jamais lancée
    python3 hors_site.py reponses [--lot AAAA-MM-JJ]   # lit et classe les réponses, n'envoie rien
    python3 hors_site.py suivi                         # lien ou mention obtenus, perdus

Fichiers :
- recherche/hors-site/carte.csv et rapports/hors-site-AAAA-MM.md : la carte des sources ;
- recherche/hors-site/cibles.csv : une ligne par page visée, avec son statut
  (a_qualifier → qualifiee → prete → en_campagne → repondu | accepte → obtenue | refusee | perdue ;
  à part : sans_contact, deja_present, a-enrichir, payant, ecartee). On ajoute des lignes, on n'en
  retire jamais : une page refusée n'est pas reproposée. Les statuts payant, ecartee et a-enrichir
  ne sont jamais poussés dans une campagne. Les variables propres à une page (titre, liste, preuve,
  rubrique, episode, nom_site, notre_page…) vont dans la note sous la forme `vars={"titre": "…"}`
  ou dans une colonne `variables` (JSON) ;
- recherche/hors-site/sequences/<type>.json : la séquence d'un type de cible (liste, media, invite…),
  avec repli sur recherche/hors-site/sequence.json, puis sur la séquence par défaut. `delai` = jours
  après le message précédent ;
- recherche/hors-site/a-completer.csv : les pages prêtes dont une variable de la séquence est vide.
  Elles ne partent pas : aucun e-mail avec un trou ;
- donnees/prive/contacts-hors-site.csv : les adresses trouvées (cle, email, source, prenom, nom),
  HORS du dépôt (ce dossier porte son propre .gitignore). Aucune donnée personnelle dans cibles.csv ;
- recherche/hors-site/lot-reponses-AAAA-MM-JJ.md : les réponses de la semaine (domaine, classe,
  brouillon de réponse pour chaque positive), pour le lot du vendredi. Le texte des réponses reste
  dans donnees/prive/reponses-hors-site.csv.

L'accroche de chaque page (colonne « accroche » : ce que la page dit, ce qui lui manque, ce qu'on
apporte) est écrite par l'agent après lecture, pas par le script. Une ligne passe à « prete » quand
l'accroche est écrite et le contact connu.

L'envoi n'est jamais fait ici : `instantly --creer` crée la campagne en brouillon, depuis les boîtes
d'envoi dédiées listées dans `hors_site.boites_envoi` (jamais l'adresse principale). Le lancement est
un geste humain dans Instantly, ou `--activer` quand la config met `autonomie.hors_site: auto`.
`reponses` ne répond à personne : il prépare les brouillons, un humain envoie.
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
STATUTS_FINAUX = {"obtenue", "refusee", "deja_present", "payant", "ecartee"}
# Jamais poussés dans une campagne, et comptés à part dans le résumé.
STATUTS_JAMAIS = ("payant", "ecartee", "a-enrichir")
STATUTS_EN_COURS = {"en_campagne", "repondu", "accepte"}
# Un contact lié à l'une de ces pages ne reçoit pas de nouveau lead : il est déjà en échange, a
# refusé, ou demande de l'argent (jamais de relance).
STATUTS_CONTACT_PRIS = STATUTS_EN_COURS | {"payant", "refusee"}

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


def statut(c: dict) -> str:
    """Le statut d'une ligne, normalisé (« a_enrichir » et « a-enrichir » sont le même)."""
    st = (c.get("statut") or "").strip().lower()
    return "a-enrichir" if st == "a_enrichir" else st


def lire_vars(c: dict) -> dict[str, str]:
    """Les variables propres à une page : `vars={…}` dans la note, puis la colonne `variables`
    (JSON, ou la même forme `vars={…}`), qui l'emporte."""
    sortie: dict[str, str] = {}
    for texte in (c.get("note") or "", c.get("variables") or ""):
        texte = texte.strip()
        i = texte.find("vars=")
        debut = i + 5 if i >= 0 else (0 if texte.startswith("{") else -1)
        if debut < 0:
            continue
        try:
            d, _ = json.JSONDecoder().raw_decode(texte[debut:].lstrip())
        except ValueError:
            continue
        if isinstance(d, dict):
            sortie.update({str(k): "" if v is None else str(v) for k, v in d.items()})
    return sortie


# Variables que la séquence peut employer et qu'Instantly remplit depuis un champ du lead.
CHAMPS_LEAD = {"firstName": "first_name", "lastName": "last_name", "companyName": "company_name",
               "email": "email", "website": "website", "personalization": "personalization",
               "jobTitle": "job_title", "phone": "phone"}
ALIAS_NOM_SITE = ("companyName", "nom_site", "nom", "site")
ALIAS_PRENOM = ("firstName", "prenom", "first_name")
ALIAS_NOM = ("lastName", "nom_contact", "last_name")
VARIABLE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


def fournie_par_instantly(nom: str) -> bool:
    """Les variables remplies par Instantly lui-même (boîte d'envoi, signature, spintax)."""
    return nom.startswith(("sendingAccount", "accountSignature", "RANDOM")) or "|" in nom


def variables_sequence(sequence: list[dict]) -> set[str]:
    """Les variables {{x}} employées dans les objets et les corps de la séquence."""
    vus = set()
    for e in sequence:
        for texte in (e.get("objet", ""), e.get("corps", "")):
            vus.update(v for v in VARIABLE.findall(texte or "") if not fournie_par_instantly(v))
    return vus


def _contact(contact) -> dict:
    if isinstance(contact, dict):
        return contact
    return {"email": contact or ""}


def _premier(*valeurs) -> str:
    return next((str(v).strip() for v in valeurs if v and str(v).strip()), "")


def lead_pour(c: dict, contact) -> dict:
    """Le lead Instantly d'une page : prénom du contact privé, nom du site, notre page à pousser.

    - firstName vient du contact privé (colonne prenom), companyName du nom du site
      (vars nom_site / companyName / nom, ou colonne nom_site), jamais du domaine ;
    - page_cible est l'URL de leur page ; notre_page (et page, pour les séquences existantes)
      est la page de notre site à pousser (vars notre_page, ou page) ;
    - toutes les autres variables de la page partent en custom variables.
    """
    ct = _contact(contact)
    v = lire_vars(c)
    notre_page = _premier(v.get("notre_page"), v.get("page"), c.get("notre_page"))
    reservees = set(ALIAS_NOM_SITE) | set(ALIAS_PRENOM) | set(ALIAS_NOM) | {"page", "notre_page"}
    custom = {k: val for k, val in v.items() if k not in reservees and k not in CHAMPS_LEAD}
    custom.update({"accroche": c.get("accroche", ""), "page_cible": c["url"]})
    if notre_page:
        custom.update({"notre_page": notre_page, "page": notre_page})
    lead = {"email": (ct.get("email") or "").strip(),
            "first_name": _premier(*(ct.get(k) for k in ALIAS_PRENOM), *(v.get(k) for k in ALIAS_PRENOM)),
            "last_name": _premier(*(ct.get(k) for k in ("nom",) + ALIAS_NOM), *(v.get(k) for k in ALIAS_NOM)),
            "company_name": _premier(*(v.get(k) for k in ALIAS_NOM_SITE), c.get("nom_site"), c.get("nom")),
            "website": c["url"], "personalization": c.get("accroche", ""),
            "custom_variables": {k: str(val) for k, val in custom.items()}}
    return {k: val for k, val in lead.items() if val or k in ("email", "website", "custom_variables")}


def valeurs_lead(lead: dict) -> dict[str, str]:
    """Ce que vaudra chaque variable de la séquence pour ce lead."""
    vals = {var: str(lead.get(champ) or "") for var, champ in CHAMPS_LEAD.items()}
    vals.update({k: str(v if v is not None else "") for k, v in (lead.get("custom_variables") or {}).items()})
    return vals


def variables_manquantes(lead: dict, variables: set[str]) -> list[str]:
    """Les variables de la séquence qui resteraient vides dans l'e-mail de ce lead."""
    vals = valeurs_lead(lead)
    return sorted(v for v in variables if not vals.get(v, "").strip())


def _email_de(c: dict, contacts: dict) -> tuple[str, dict]:
    ct = _contact(contacts.get(c["url"]) or contacts.get(c.get("domaine", "")) or "")
    return (ct.get("email") or "").strip(), ct


def leads_instantly(cibles: list[dict], contacts: dict, type_: str = "") -> list[dict]:
    """Les lignes prêtes (accroche écrite, contact connu) au format des leads Instantly.

    `contacts` : clé (url ou domaine) → e-mail, ou → ligne du fichier privé (email, prenom, nom).
    Un seul lead par e-mail : quand une même adresse couvre plusieurs pages, on garde la page au
    meilleur score, tous types confondus ; un contact déjà en campagne, qui a refusé ou qui demande
    de l'argent (en_campagne, repondu, accepte, refusee, payant) n'en reçoit pas d'autre. Les autres restent « prete » et serviront à la campagne
    suivante (voir `doublons_de_contact`). `type_` ne garde que les pages de ce type.
    """
    occupes = {_email_de(c, contacts)[0].lower() for c in cibles if statut(c) in STATUTS_CONTACT_PRIS} - {""}
    meilleures: dict[str, tuple] = {}
    for c in cibles:
        email, ct = _email_de(c, contacts)
        if statut(c) != "prete" or not email or not c.get("accroche") or email.lower() in occupes:
            continue
        cle = email.lower()
        if cle not in meilleures or _score(c) > _score(meilleures[cle][1]):
            meilleures[cle] = (dict(ct, email=email), c)
    return [lead_pour(c, ct) for ct, c in meilleures.values()
            if not type_ or (c.get("type") or "") == type_]


def doublons_de_contact(cibles: list[dict], contacts: dict, leads: list[dict]) -> dict[str, str]:
    """Pages prêtes écartées parce que leur contact a déjà un lead : url écartée → url gardée."""
    gardee = {l["email"].lower(): l["website"] for l in leads}
    ecartees = {}
    for c in cibles:
        email = _email_de(c, contacts)[0].lower()
        if statut(c) == "prete" and c.get("accroche") and email in gardee and gardee[email] != c["url"]:
            ecartees[c["url"]] = gardee[email]
    return ecartees


def charger_sequence(dossier: Path, type_: str = "") -> tuple[list[dict], str]:
    """La séquence d'un type : sequences/<type>.json, sinon sequence.json, sinon la séquence par
    défaut. Renvoie aussi d'où elle vient."""
    candidats = ([dossier / "sequences" / f"{type_}.json"] if type_ else []) + [dossier / "sequence.json"]
    for f in candidats:
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8")), str(f.relative_to(dossier))
    return SEQUENCE_DEFAUT, "défaut"


def trier_leads(leads: list[dict], sequence_de) -> tuple[list[dict], list[dict]]:
    """Sépare les leads complets de ceux à compléter. `sequence_de(lead)` donne la séquence du lead."""
    complets, a_completer = [], []
    for l in leads:
        manque = variables_manquantes(l, variables_sequence(sequence_de(l)))
        (a_completer if manque else complets).append(dict(l, _manque=manque) if manque else l)
    return complets, a_completer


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


INSTANTLY = "https://api.instantly.ai/api/v2/"


def instantly(methode: str, chemin: str, corps: dict | None = None) -> dict:
    """Un appel à l'API Instantly v2 (Bearer ; l'API refuse les requêtes sans User-Agent de navigateur)."""
    cle = os.environ.get("INSTANTLY_API_KEY") or os.environ.get("INSTANTLY_API", "")
    if not cle:
        raise SystemExit("Clé Instantly absente (INSTANTLY_API_KEY ou INSTANTLY_API dans l'environnement).")
    req = urllib.request.Request(INSTANTLY + chemin, method=methode,
                                 data=json.dumps(corps).encode() if corps is not None else None,
                                 headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json",
                                          "User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Instantly a refusé ({e.code}) : {e.read()[:300].decode('utf-8', 'ignore')}")


# `delai` : jours d'attente après le message précédent (0 pour le premier). Une seule relance.
SEQUENCE_DEFAUT = [
    {"delai": 0, "objet": "Une précision pour votre page",
     "corps": "Bonjour,\n\n{{accroche}}\n\nSi c'est utile, je vous envoie un paragraphe prêt à insérer "
              "(qui nous sommes, pour qui, ce qui nous distingue, avec les chiffres vérifiables). "
              "Vous gardez la main sur le texte et sur la place.\n\n{{sendingAccountFirstName}}"},
    {"delai": 7, "objet": "", "corps": "Je me permets de remonter mon message : le paragraphe est prêt "
                                       "si vous mettez la page à jour ce trimestre.\n\n{{sendingAccountFirstName}}"},
]


def etapes_instantly(sequence: list[dict]) -> list[dict]:
    """Les étapes au format Instantly v2.

    Dans l'API v2, `sequences[0].steps[i].delay` est le délai AVANT L'E-MAIL SUIVANT, en jours
    (`delay_unit`, « days » par défaut), et non le délai avant l'étape elle-même (schéma OpenAPI
    https://api.instantly.ai/openapi/api_v2.json : « The delay value before sending the NEXT
    email »). Nos fichiers disent l'inverse, plus naturel : `delai` = jours après le message
    précédent. On décale donc d'un cran : la première étape porte le `delai` de la relance, la
    dernière 0. Une relance à `delai: 7` part 7 jours après le premier message ; la réponse du
    contact arrête la séquence (`stop_on_reply`).
    """
    etapes = []
    for i, e in enumerate(sequence):
        suivant = int(sequence[i + 1].get("delai", 0)) if i + 1 < len(sequence) else 0
        etapes.append({"type": "email", "delay": suivant, "delay_unit": "days",
                       "variants": [{"subject": e.get("objet", ""), "body": e.get("corps", "").replace("\n", "<br>")}]})
    return etapes


def corps_campagne(nom: str, boites: list[str], plafond: int, sequence: list[dict]) -> dict:
    jours = {str(i): i in range(1, 6) for i in range(0, 7)}
    return {"name": nom, "email_list": boites, "daily_limit": plafond, "stop_on_reply": True, "text_only": True,
            "campaign_schedule": {"schedules": [{"name": "Jours ouvrés", "timing": {"from": "09:00", "to": "17:30"},
                                                 "days": jours,
                                                 # Instantly refuse « Europe/Paris » ; Belgrade est sur le même fuseau.
                                                 "timezone": "Europe/Belgrade"}]},
            "sequences": [{"steps": etapes_instantly(sequence)}]}


# ─── Réponses ─────────────────────────────────────────────────────

CLASSES = ("positive", "prix", "conditions", "non", "absence", "renvoi", "a_lire")
# Statut de la page selon la classe de la réponse ; absence : rien ne change.
STATUT_REPONSE = {"positive": "accepte", "prix": "payant", "conditions": "repondu", "non": "refusee",
                  "renvoi": "repondu", "a_lire": "repondu"}
# Une réponse ne fait bouger que ces statuts : jamais une page obtenue, refusée ou payante.
STATUTS_MODIFIABLES = {"prete", "qualifiee", "en_campagne", "repondu", "accepte"}

_CITATION = re.compile(r"^\s*(>|le .{3,80} a écrit|on .{3,80} wrote|de\s*:|from\s*:|-{2,}\s*(original|message)|"
                       r"envoyé de mon|sent from my|_{5,})", re.I)
_ABSENCE = re.compile(r"(je suis|actuellement) (actuellement )?absente?\b|out of (the )?office|en congés?|réponse automatique|message automatique|"
                      r"automatic reply|auto-?reply|de retour (le|à partir|lundi|mardi|mercredi|jeudi|vendredi)|"
                      r"back (in the office )?on|away from (the|my) (office|desk)|congé (maternité|paternité|parental)", re.I)
_PRIX = re.compile(r"tarif|\bprix\b|€|\beur(os?)?\b|payant|sponsoris|r[ée]mun[ée]r|factur|devis|\bco[uû]t|"
                   r"publi-?r[ée]dactionnel|contenu (de )?marque|participation financi|\bprice|pricing|\bfees?\b|"
                   r"\bpaid\b|rate card|sponsored", re.I)
_NON = re.compile(r"\bnon merci|pas int[ée]ress|ne (sommes|suis) pas (int|preneur)|pas pour (le moment|l'instant|nous)|"
                  r"ne souhait|ne pas donner suite|ne donnerons pas suite|d[ée]sinscri|ne plus (me|nous) (contacter|écrire)|"
                  r"retirez[- ]moi|n'acceptons (pas|plus)|nous ne (publions|faisons|référençons) pas|"
                  r"not interested|no thanks|unsubscribe|remove me|we don't accept|we do not accept", re.I)
_RENVOI = re.compile(r"(contacte[rz]|écrire|écrivez|adresse[rz][- ]vous|voir avec|passer par) (à |a )?(mon|ma|notre|"
                     r"la personne|le service|l'équipe|la rédaction|[\w.+-]+@)|transf[ée]r|la bonne personne|"
                     r"coll[eè]gue|en charge (de|du)|s'occupe (de|du)|forward|reach out to|in charge of|right person", re.I)
_CONDITIONS = re.compile(r"à condition|sous réserve|en échange|en retour|lien retour|r[ée]ciproq|exclusi|in[ée]dit|"
                         r"dofollow|nofollow|nos conditions|notre charte|guidelines|requirements|on condition", re.I)
_POSITIVE = re.compile(r"\boui\b|avec plaisir|volontiers|int[ée]ress[ée]|ça m'int|bonne id[ée]e|pourquoi pas|"
                       r"d'accord|\bok\b|envoyez|je veux bien|partant|\byes\b|\bsure\b|happy to|sounds good|"
                       r"send (it|me|us)|let's|go ahead", re.I)


def texte_reponse(email: dict) -> str:
    """Le texte d'une réponse, sans le message cité en dessous (notre e-mail d'origine)."""
    corps = email.get("body") or {}
    texte = corps.get("text") if isinstance(corps, dict) else str(corps)
    if not texte:
        html = (corps.get("html") if isinstance(corps, dict) else "") or email.get("content_preview") or ""
        html = re.sub(r"(?is)<(blockquote|style|script).*?</\1>", "\n", html)
        texte = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", html)
        texte = re.sub(r"<[^>]+>", " ", texte).replace("&nbsp;", " ").replace("&#39;", "'").replace("&amp;", "&")
    lignes = []
    for ligne in texte.splitlines():
        if _CITATION.search(ligne):
            break
        lignes.append(ligne)
    return "\n".join(lignes).strip()


def classer_reponse(texte: str, auto: bool = False) -> str:
    """positive, prix (on nous demande de l'argent), conditions, non, absence, renvoi (vers quelqu'un
    d'autre) ou a_lire (rien de sûr : un humain lit)."""
    if auto or _ABSENCE.search(texte):
        return "absence"
    for classe, motif in (("prix", _PRIX), ("non", _NON), ("renvoi", _RENVOI), ("conditions", _CONDITIONS),
                          ("positive", _POSITIVE)):
        if motif.search(texte):
            return classe
    return "a_lire"


BROUILLONS = {
    "liste": "Bonjour,\n\nMerci pour votre retour. Voici la fiche, au format de votre article « {liste} » : "
             "[nom, ville, pour qui, ce qui nous distingue, une preuve vérifiable, lien vers {notre_page}].\n\n"
             "Dites-moi si vous préférez une autre longueur ou d'autres éléments.\n\n{signature}",
    "echange": "Bonjour,\n\nMerci. Je cite votre article « {titre} » dans notre page {notre_page}, à l'endroit où il "
               "aide nos lecteurs ; je vous envoie le lien dès que c'est en ligne. De votre côté, voici la phrase "
               "et le lien proposés : [phrase].\n\n{signature}",
    "invite": "Bonjour,\n\nMerci pour votre accord. Voici le plan de l'article « {titre} » : [plan en 5 points]. "
              "Je peux vous le remettre sous dix jours ; dites-moi votre format (longueur, images, signature)."
              "\n\n{signature}",
    "podcast": "Bonjour,\n\nMerci ! Voici trois angles possibles pour l'épisode : [angles]. Mes disponibilités pour "
               "l'enregistrement : [dates]. Dites-moi ce qui vous convient.\n\n{signature}",
    "partenaire": "Bonjour,\n\nMerci ! Voici le déroulé d'une page : [déroulé]. Deux dates possibles : [dates]. "
                  "Je prépare ensuite la page récap qui cite votre site.\n\n{signature}",
    "media": "Bonjour,\n\nMerci de votre intérêt. Voici les données, avec leur méthode de relevé : [données, "
             "méthode, lien vers {notre_page}]. Je reste disponible pour un échange de dix minutes.\n\n{signature}",
    "": "Bonjour,\n\nMerci pour votre retour. Voici ce que je vous propose : [élément promis dans le premier "
        "message].\n\n{signature}",
}


class _Trous(dict):
    def __missing__(self, cle):
        return f"[à compléter : {cle}]"


def brouillon_reponse(c: dict, signature: str, modeles: dict | None = None) -> str:
    """Le brouillon de réponse à une réponse positive, selon le type de la page. Sans nom ni e-mail :
    un humain complète et envoie."""
    modeles = {**BROUILLONS, **(modeles or {})}
    modele = modeles.get(c.get("type") or "", modeles[""])
    v = lire_vars(c)
    v.setdefault("notre_page", v.get("page", ""))
    valeurs = _Trous({k: val for k, val in v.items() if val})
    valeurs["signature"] = signature or "[signature]"
    return modele.format_map(valeurs)


def emails_recus(campagne_id: str, depuis: str = "", pages_max: int = 20) -> list[dict]:
    """Les e-mails reçus sur une campagne : GET emails?campaign_id=…&email_type=received, page par
    page (`starting_after` = `next_starting_after` de la page précédente)."""
    sortie, apres = [], ""
    for _ in range(pages_max):
        params = {"campaign_id": campagne_id, "email_type": "received", "limit": 100, "sort_order": "asc"}
        if depuis:
            params["min_timestamp_created"] = depuis
        if apres:
            params["starting_after"] = apres
        d = instantly("GET", "emails?" + urllib.parse.urlencode(params))
        items = d.get("items") or []
        sortie += items
        apres = d.get("next_starting_after") or ""
        if not items or not apres:
            break
    return sortie


def campagnes_par_nom(noms: set[str]) -> dict[str, str]:
    """Les campagnes Instantly dont le nom est dans `noms` (ou dont l'id y est) : id → nom."""
    trouvees = {}
    for nom in sorted(n for n in noms if n):
        if re.fullmatch(r"[0-9a-f-]{36}", nom):
            trouvees[nom] = nom
            continue
        d = instantly("GET", "campaigns?" + urllib.parse.urlencode({"search": nom, "limit": 100}))
        trouvees.update({it["id"]: it.get("name", "") for it in d.get("items") or [] if it.get("name") == nom})
    return trouvees


def cible_de_reponse(email: dict, cibles: list[dict], contacts: dict) -> dict | None:
    """La page visée à laquelle répond un e-mail : par l'adresse du lead dans le fichier privé, puis
    par le domaine de l'adresse. Préfère une page en cours (en_campagne, repondu, accepte)."""
    adresse = (email.get("lead") or email.get("from_address_email") or "").strip().lower()
    cles = {cle for cle, ct in contacts.items() if (_contact(ct).get("email") or "").strip().lower() == adresse}
    dom = adresse.rsplit("@", 1)[-1].removeprefix("www.") if "@" in adresse else ""
    candidates = [c for c in cibles if c["url"] in cles or c.get("domaine") in cles]
    candidates = candidates or [c for c in cibles if dom and c.get("domaine") == dom]
    candidates.sort(key=lambda c: (statut(c) not in STATUTS_EN_COURS, -_score(c)))
    return candidates[0] if candidates else None


def vendredi(jour: dt.date) -> dt.date:
    """Le vendredi du lot : aujourd'hui si c'est vendredi, sinon le prochain."""
    return jour + dt.timedelta(days=(4 - jour.weekday()) % 7)


# ─── Fichiers ─────────────────────────────────────────────────────

def lire(chemin: Path) -> list[dict]:
    if not chemin.exists():
        return []
    with chemin.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def champs_de(lignes: list[dict], champs: list[str]) -> list[str]:
    """Les colonnes attendues, plus celles qu'une autre main a ajoutées (variables, nom_site,
    prenom…) : on ne perd jamais une colonne en réécrivant un fichier."""
    extra = [k for l in lignes for k in l if k and k not in champs and not k.startswith("_")]
    return champs + list(dict.fromkeys(extra))


def ecrire(chemin: Path, lignes: list[dict], champs: list[str]) -> None:
    champs = champs_de(lignes, champs)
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


def lire_contacts(racine: Path) -> dict[str, dict]:
    """clé (url ou domaine) → ligne du fichier privé (email, et si connus prenom, nom)."""
    return {c["cle"]: c for c in lire(dossier_prive(racine) / "contacts-hors-site.csv") if c.get("email")}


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
    dossier = racine / "recherche" / "hors-site"
    fichier = dossier / "cibles.csv"
    cibles = lire(fichier)
    contacts = lire_contacts(racine)
    tous = leads_instantly(cibles, contacts)
    ecartees = doublons_de_contact(cibles, contacts, tous)
    type_de = {c["url"]: c.get("type") or "" for c in cibles}
    sequences: dict[str, tuple[list[dict], str]] = {}

    def sequence_de(lead: dict) -> list[dict]:
        t = type_de.get(lead["website"], "")
        if t not in sequences:
            sequences[t] = charger_sequence(dossier, t)
        return sequences[t][0]

    complets, a_completer = trier_leads(tous, sequence_de)
    rapport = dossier / "a-completer.csv"
    if a_completer:
        ecrire(rapport, [{"url": l["website"], "domaine": domaine(l["website"]), "type": type_de.get(l["website"], ""),
                          "manque": ", ".join(l["_manque"])} for l in a_completer], ["url", "domaine", "type", "manque"])
    elif rapport.exists():
        rapport.unlink()
    leads = [l for l in complets if not a.type or type_de.get(l["website"]) == a.type]
    a_completer = [l for l in a_completer if not a.type or type_de.get(l["website"]) == a.type]
    vus = [c for c in cibles if not a.type or c.get("type") == a.type]
    jamais = {st: sum(statut(c) == st for c in vus) for st in STATUTS_JAMAIS}
    boites = [b for b in lire_liste("hors_site.boites_envoi") if b.strip()]
    plafond = int(lire_valeur("hors_site.plafond_jour") or 20)
    print(f"  {len(leads)} contact(s) prêt(s){f' (type {a.type})' if a.type else ''} ; "
          f"{len(a_completer)} à compléter (→ {rapport.relative_to(racine)}) ; "
          f"{len(ecartees)} page(s) gardée(s) pour la campagne suivante (même contact) ; "
          f"boîtes d'envoi : {len(boites)} ; plafond {plafond}/jour par boîte")
    print("  Jamais poussées : " + ", ".join(f"{st} {n}" for st, n in jamais.items()))
    for l in a_completer[:10]:
        print(f"    à compléter  {type_de.get(l['website'], ''):<11} {domaine(l['website']):<28} manque {', '.join(l['_manque'])}")
    types = sorted({type_de.get(l["website"], "") for l in leads})
    sources = {t: charger_sequence(dossier, t)[1] for t in types}
    for t in types:
        n = sum(type_de.get(l["website"]) == t for l in leads)
        print(f"    {t or '(sans type)':<12} {n:>3} lead(s), séquence {sources[t]}")
    if not leads:
        print("  Rien à envoyer : il faut des lignes « prete » (accroche écrite, contact connu, variables remplies).")
        return 1
    if not boites:
        print("  hors_site.boites_envoi est vide : listez les boîtes dédiées (jamais l'adresse principale).")
        return 1
    if len(set(sources.values())) > 1:
        print("  Plusieurs séquences selon le type : une campagne par type, avec --type "
              + " | ".join(t for t in types if t) + ".")
        if a.creer:
            return 1
    if not a.creer:
        print("  Simulation (ajoutez --creer pour créer la campagne en brouillon dans Instantly) :")
        for l in leads[:10]:
            print(f"    {l.get('company_name') or domaine(l['website']):<28} {l['personalization'][:70]}")
        return 0
    sequence = sequence_de(leads[0])
    camp = instantly("POST", "campaigns", corps_campagne(a.campagne, boites, plafond, sequence))
    cid = camp.get("id", "")
    for l in leads:
        instantly("POST", "leads", dict(l, campaign=cid))
    urls = {l["website"] for l in leads}
    for c in cibles:
        if c["url"] in urls:
            c["statut"], c["campagne"], c["maj_le"] = "en_campagne", a.campagne, dt.date.today().isoformat()
        elif c["url"] in ecartees:
            c["note"] = f"même contact que {ecartees[c['url']]}" + (f" ; {c['note']}" if c.get("note") else "")
    ecrire(fichier, cibles, CHAMPS_CIBLES)
    print(f"  Campagne « {a.campagne} » créée EN BROUILLON ({cid}), {len(leads)} leads. Rien n'est parti.")
    if a.activer:
        if (lire_valeur("autonomie.hors_site") or "proposer").strip() != "auto":
            print("  --activer ignoré : autonomie.hors_site n'est pas « auto ». Lancement à faire dans Instantly.")
        else:
            instantly("POST", f"campaigns/{cid}/activate", {})
            print("  Campagne lancée (autonomie.hors_site: auto).")
    return 0


CHAMPS_REPONSES = ["id", "date", "campagne", "lead", "cle", "domaine", "classe", "texte"]


def cmd_reponses(a, racine: Path) -> int:
    """Lit les réponses reçues, les classe, met à jour cibles.csv et écrit le lot du vendredi.
    N'envoie rien."""
    dossier = racine / "recherche" / "hors-site"
    fichier = dossier / "cibles.csv"
    cibles = lire(fichier)
    contacts = lire_contacts(racine)
    noms = set(a.campagne or []) or {c.get("campagne", "").strip() for c in cibles} - {""}
    if not noms:
        print("  Aucune campagne hors-site connue (colonne « campagne » vide) : rien à lire.")
        return 1
    campagnes = campagnes_par_nom(noms)
    if not campagnes:
        print(f"  Aucune campagne Instantly ne porte ces noms : {', '.join(sorted(noms))}.")
        return 1
    prive = dossier_prive(racine) / "reponses-hors-site.csv"
    deja = lire(prive)
    connus = {r["id"] for r in deja}
    nouvelles = []
    for cid, nom in campagnes.items():
        for e in emails_recus(cid, a.depuis):
            if e.get("id") and e["id"] not in connus:
                nouvelles.append((nom, e))
                connus.add(e["id"])
    nouvelles.sort(key=lambda x: x[1].get("timestamp_email") or x[1].get("timestamp_created") or "")
    signature = lire_valeur("hors_site.signature") or identite()[0]
    modeles_f = dossier / "brouillons.json"
    modeles = json.loads(modeles_f.read_text(encoding="utf-8")) if modeles_f.exists() else {}
    jour = dt.date.today().isoformat()
    lot, change = [], False
    for nom, e in nouvelles:
        texte = texte_reponse(e)
        classe = classer_reponse(texte, auto=bool(e.get("is_auto_reply")))
        c = cible_de_reponse(e, cibles, contacts)
        adresse = (e.get("lead") or e.get("from_address_email") or "").lower()
        dom = c.get("domaine") if c else adresse.rsplit("@", 1)[-1]
        deja.append({"id": e["id"], "date": (e.get("timestamp_email") or "")[:10], "campagne": nom, "lead": adresse,
                     "cle": c["url"] if c else "", "domaine": dom, "classe": classe, "texte": texte[:1500]})
        nouveau = STATUT_REPONSE.get(classe)
        avant = statut(c) if c else ""
        if c and nouveau and avant in STATUTS_MODIFIABLES:
            c["statut"], c["maj_le"], change = nouveau, jour, True
            c["note"] = f"réponse du {jour} : {classe}" + (f" ; {c['note']}" if c.get("note") else "")
        entree = {"domaine": dom, "classe": classe, "statut": statut(c) if c else "",
                  "brouillon": brouillon_reponse(c or {}, signature, modeles) if classe == "positive" else ""}
        lot.append(entree)
        print(f"  {classe:<10} {dom:<30} {avant or '?'} → {entree['statut'] or '(page inconnue)'}")
    ecrire(prive, deja, CHAMPS_REPONSES)
    if change:
        ecrire(fichier, cibles, CHAMPS_CIBLES)
    date_lot = a.lot or vendredi(dt.date.today()).isoformat()
    sortie = dossier / f"lot-reponses-{date_lot}.md"
    ecrire_lot(sortie, date_lot, lot)
    par_classe = defaultdict(int)
    for l in lot:
        par_classe[l["classe"]] += 1
    print(f"  {len(nouvelles)} réponse(s) nouvelle(s) sur {len(campagnes)} campagne(s) : "
          + (", ".join(f"{k} {v}" for k, v in sorted(par_classe.items())) or "aucune")
          + f" → {sortie.relative_to(racine)}. Rien n'est envoyé.")
    return 0


QUE_FAIRE = {"positive": "relire le brouillon, compléter, envoyer depuis Instantly",
             "prix": "payant : pas de relance ; décider s'il vaut un lien sponsorisé (rel=\"sponsored\")",
             "conditions": "lire les conditions dans Instantly, accepter ou non",
             "non": "rien : la page est refusée, on ne la recontacte pas",
             "absence": "rien : la relance repartira au retour",
             "renvoi": "trouver le contact indiqué, l'ajouter dans donnees/prive/ (pas ici)",
             "a_lire": "lire la réponse dans Instantly et choisir le statut"}


def ecrire_lot(sortie: Path, date_lot: str, nouvelles: list[dict]) -> None:
    """Le lot du vendredi : domaine, classe, statut et brouillon. Jamais d'adresse ni de nom.
    Un second passage dans la semaine ajoute ses réponses au même lot."""
    donnees = sortie.with_suffix(".json")
    lot = json.loads(donnees.read_text(encoding="utf-8")) if donnees.exists() else []
    lot += nouvelles
    sortie.parent.mkdir(parents=True, exist_ok=True)
    donnees.write_text(json.dumps(lot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = [f"# Réponses hors-site, lot du {date_lot}", "",
          f"{len(lot)} réponse(s). Rien n'est envoyé : chaque brouillon attend une relecture humaine.", "",
          "| Domaine | Classe | Statut | À faire |", "|---|---|---|---|"]
    md += [f"| {l['domaine']} | {l['classe']} | {l['statut']} | {QUE_FAIRE.get(l['classe'], '')} |" for l in lot]
    for l in lot:
        if l.get("brouillon"):
            md += ["", f"## {l['domaine']}", "", "```text", l["brouillon"], "```"]
    sortie.write_text("\n".join(md) + "\n", encoding="utf-8")


def cmd_suivi(a, racine: Path) -> int:
    marque, nous, conc = identite()
    fichier = racine / "recherche" / "hors-site" / "cibles.csv"
    cibles = lire(fichier)
    vues = 0
    for c in cibles:
        if statut(c) not in {"en_campagne", "repondu", "accepte", "obtenue"}:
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
    c.add_argument("--type", default="", help="ne pousser que les pages de ce type (une campagne par type)")
    c = sp.add_parser("reponses")
    c.add_argument("--campagne", nargs="*", help="nom(s) ou id(s) de campagne ; défaut : colonne campagne")
    c.add_argument("--depuis", default="", help="ne lire que les e-mails reçus après (AAAA-MM-JJ)")
    c.add_argument("--lot", default="", help="date du lot (défaut : le vendredi qui vient)")
    sp.add_parser("suivi")
    a = p.parse_args(argv)
    racine = racine_projet()
    return {"carte": cmd_carte, "cibles": cmd_cibles, "qualifier": cmd_qualifier, "instantly": cmd_instantly,
            "reponses": cmd_reponses, "suivi": cmd_suivi}[a.cmd](a, racine)


if __name__ == "__main__":
    sys.exit(main())
