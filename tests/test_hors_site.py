import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hors_site as h  # noqa: E402

RELEVE = [
    {"mois": "2026-12", "id": "P1", "moteur": "openai", "funnel": "BOFU", "nomme": "False",
     "concurrents_nommes": "Acme", "sources": "blogtech.fr, acme.com, g2.com",
     "pages": "https://blogtech.fr/meilleurs-crm-pme | https://acme.com/tarifs | https://www.g2.com/categories/crm"},
    {"mois": "2026-12", "id": "P2", "moteur": "claude", "funnel": "TOFU", "nomme": "True",
     "concurrents_nommes": "", "sources": "nous.fr, blogtech.fr",
     "pages": "https://nous.fr/guide | https://blogtech.fr/meilleurs-crm-pme"},
    {"mois": "2026-11", "id": "P1", "moteur": "openai", "funnel": "BOFU", "nomme": "False",
     "concurrents_nommes": "", "sources": "vieux.fr", "pages": "https://vieux.fr/x"},
]


def test_types_de_source():
    assert h.type_source("nous.fr", nous="nous.fr") == "nous"
    assert h.type_source("acme.com", concurrents=["Acme"]) == "concurrent"
    assert h.type_source("g2.com") == "avis"
    assert h.type_source("entreprendre.service-public.fr") == "officiel"
    assert h.type_source("blogtech.fr", "https://blogtech.fr/meilleurs-crm-pme") == "liste"
    assert h.type_source("blogtech.fr", "https://blogtech.fr/actu") == "media"


def test_carte_du_dernier_mois():
    lignes = h.carte(h.lignes_releve(RELEVE), "nous.fr", ["Acme"])
    par_dom = {l["domaine"]: l for l in lignes}
    assert "vieux.fr" not in par_dom
    assert par_dom["blogtech.fr"]["lectures"] == 2 and par_dom["blogtech.fr"]["nous_nommes"] == 1
    assert par_dom["blogtech.fr"]["type"] == "liste"


def test_cibles_ecartent_nos_pages_et_les_concurrents():
    cibles = h.cibles_depuis_releve(h.lignes_releve(RELEVE), "nous.fr", ["Acme"])
    urls = [c["url"] for c in cibles]
    assert urls[0] == "https://blogtech.fr/meilleurs-crm-pme"   # liste, BOFU, concurrent nommé : 3 × 2 × 1,5
    assert cibles[0]["score"] == 9.0
    assert "https://acme.com/tarifs" not in urls and not any("nous.fr" in u for u in urls)


def test_fusion_garde_statut_et_accroche():
    existantes = [{"url": "https://a.fr/top", "domaine": "a.fr", "statut": "prete", "accroche": "écrite",
                   "score": "1"}, {"url": "https://b.fr/x", "domaine": "b.fr", "statut": "refusee", "score": "9"}]
    nouvelles = [{"url": "https://a.fr/top", "domaine": "a.fr", "score": 5}, {"url": "https://b.fr/x", "score": 50},
                 {"url": "https://c.fr/y", "domaine": "c.fr", "score": 2}]
    toutes = {c["url"]: c for c in h.fusionner_cibles(existantes, nouvelles, "2026-12-19")}
    assert toutes["https://a.fr/top"]["statut"] == "prete" and toutes["https://a.fr/top"]["accroche"] == "écrite"
    assert toutes["https://a.fr/top"]["score"] == 5
    assert toutes["https://b.fr/x"]["score"] == "9"          # ligne finale : on n'y touche plus
    assert toutes["https://c.fr/y"]["statut"] == "a_qualifier"


def test_analyse_de_page_et_leads():
    r = h.analyser_page("## 1. Acme\n## 2. Zeta\nContact : redac@blogtech.fr logo@2x.png", "Nous", "nous.fr", ["Acme"])
    assert not r["nous_present"] and r["concurrents"] == ["Acme"] and r["emails"] == ["redac@blogtech.fr"]
    assert r["elements"] == 2
    cibles = [{"url": "https://blogtech.fr/top", "domaine": "blogtech.fr", "statut": "prete", "accroche": "Il manque X."},
              {"url": "https://autre.fr/top", "domaine": "autre.fr", "statut": "qualifiee", "accroche": "y"}]
    leads = h.leads_instantly(cibles, {"https://blogtech.fr/top": "redac@blogtech.fr"})
    assert len(leads) == 1 and leads[0]["custom_variables"]["accroche"] == "Il manque X."


def test_un_seul_lead_par_contact():
    cibles = [{"url": f"https://site.fr/p{i}", "domaine": "site.fr", "statut": "prete", "accroche": "a",
               "score": s} for i, s in ((1, "3"), (2, "9.5"), (3, "4"))]
    cibles.append({"url": "https://autre.fr/x", "domaine": "autre.fr", "statut": "prete", "accroche": "b", "score": 1})
    contacts = {"site.fr": "Redac@site.fr", "https://site.fr/p1": "redac@site.fr", "autre.fr": "c@autre.fr"}
    leads = h.leads_instantly(cibles, contacts)
    assert len(leads) == 2
    assert {l["website"] for l in leads} == {"https://site.fr/p2", "https://autre.fr/x"}
    ecartees = h.doublons_de_contact(cibles, contacts, leads)
    assert ecartees == {"https://site.fr/p1": "https://site.fr/p2", "https://site.fr/p3": "https://site.fr/p2"}


def test_pages_contact():
    texte = '<a href="/contactez-nous">x</a> [Mentions](https://blog.fr/mentions-legales) <a href="https://autre.fr/contact">'
    pages = h.pages_contact("https://blog.fr/top-10", texte)
    assert pages[0] == "https://blog.fr/contactez-nous" and "https://blog.fr/mentions-legales" in pages
    assert not any("autre.fr" in p for p in pages) and len(pages) <= 6
