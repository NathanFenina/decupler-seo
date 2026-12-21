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


# ─── 3.29.0 : séquences par type, variables, réponses ─────────────

import contextlib  # noqa: E402
import csv  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402
from argparse import Namespace  # noqa: E402
from unittest import mock  # noqa: E402

SEQ_LISTE = [{"delai": 0, "objet": "{{liste}} : une agence à ajouter ?",
              "corps": "Bonjour {{firstName}},\n\n{{preuve}} ; notre page {{page}}.\n\n{{sendingAccountFirstName}}"},
             {"delai": 7, "objet": "", "corps": "Je remonte mon message."}]
SEQ_MEDIA = [{"delai": 0, "objet": "Une donnée pour {{companyName}}", "corps": "Bonjour {{firstName}}, {{accroche}}"},
             {"delai": 7, "objet": "", "corps": "Je remonte."}]
CHAMPS = h.CHAMPS_CIBLES


def _cible(url, type_, statut="prete", vars_=None, score="5", **extra):
    note = "contact trouvé" + (f" ; vars={json.dumps(vars_, ensure_ascii=False)}" if vars_ is not None else "")
    ligne = {k: "" for k in CHAMPS}
    ligne.update({"url": url, "domaine": h.domaine(url), "type": type_, "statut": statut, "score": score,
                  "accroche": f"Accroche pour {h.domaine(url)}.", "note": note})
    ligne.update(extra)
    return ligne


class _Projet(unittest.TestCase):
    """Un projet isolé : cibles.csv, séquences, contacts privés ; l'API Instantly est simulée."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory(prefix="hors-site-")
        self.racine = Path(self._t.name)
        self.hs = self.racine / "recherche" / "hors-site"
        (self.hs / "sequences").mkdir(parents=True)
        self.appels = []
        self.reponses_api = {}
        patches = [mock.patch.object(h, "instantly", side_effect=self._api),
                   mock.patch.object(h, "lire_liste", side_effect=lambda k: ["envoi@exemple-envoi.fr"]
                                     if k == "hors_site.boites_envoi" else []),
                   mock.patch.object(h, "lire_valeur", side_effect=lambda k, d="": {"hors_site.plafond_jour": "15",
                                                                                    "projet.nom": "Exemple"}.get(k, d)),
                   mock.patch.object(h, "identite", return_value=("Exemple", "exemple.fr", []))]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self._t.cleanup()

    def _api(self, methode, chemin, corps=None):
        self.appels.append((methode, chemin, corps))
        for prefixe, reponse in self.reponses_api.items():
            if chemin.startswith(prefixe):
                return reponse(chemin) if callable(reponse) else reponse
        return {"id": "camp-1"} if chemin == "campaigns" else {}

    def cibles(self, lignes, champs=CHAMPS):
        h.ecrire(self.hs / "cibles.csv", lignes, champs)

    def contacts(self, lignes):
        h.ecrire(h.dossier_prive(self.racine) / "contacts-hors-site.csv", lignes, ["cle", "email", "source", "prenom"])

    def lancer(self, fonction, **args):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = fonction(Namespace(**args), self.racine)
        return code, sortie.getvalue()

    def lire_cibles(self):
        return {c["url"]: c for c in h.lire(self.hs / "cibles.csv")}


class SequencesParType(_Projet):
    def test_sequence_du_type_puis_repli(self):
        (self.hs / "sequences" / "liste.json").write_text(json.dumps(SEQ_LISTE), encoding="utf-8")
        seq, source = h.charger_sequence(self.hs, "liste")
        self.assertEqual(source, "sequences/liste.json")
        self.assertEqual(seq[0]["objet"], SEQ_LISTE[0]["objet"])
        self.assertEqual(h.charger_sequence(self.hs, "media")[1], "défaut")
        (self.hs / "sequence.json").write_text(json.dumps(SEQ_MEDIA), encoding="utf-8")
        self.assertEqual(h.charger_sequence(self.hs, "media")[1], "sequence.json")   # usage actuel conservé
        self.assertEqual(h.charger_sequence(self.hs, "")[1], "sequence.json")

    def test_une_campagne_par_type(self):
        (self.hs / "sequences" / "liste.json").write_text(json.dumps(SEQ_LISTE), encoding="utf-8")
        (self.hs / "sequences" / "media.json").write_text(json.dumps(SEQ_MEDIA), encoding="utf-8")
        self.cibles([_cible("https://a.exemple.fr/top", "liste", vars_={"liste": "Top", "preuve": "p",
                                                                         "notre_page": "exemple.fr/x/"}),
                     _cible("https://b.exemple.fr/actu", "media", vars_={"nom_site": "Le Média"})])
        self.contacts([{"cle": "https://a.exemple.fr/top", "email": "a@a.exemple.fr", "prenom": "Alex"},
                       {"cle": "b.exemple.fr", "email": "b@b.exemple.fr", "prenom": "Bea"}])
        code, sortie = self.lancer(h.cmd_instantly, campagne="hors-site", creer=True, activer=False, type="")
        self.assertEqual(code, 1)                       # deux séquences : on exige --type
        self.assertIn("--type", sortie)
        self.assertFalse([a for a in self.appels if a[0] == "POST"])
        code, _ = self.lancer(h.cmd_instantly, campagne="hors-site media", creer=True, activer=False, type="media")
        self.assertEqual(code, 0)
        camp = next(c for m, ch, c in self.appels if ch == "campaigns")
        self.assertEqual(camp["sequences"][0]["steps"][0]["variants"][0]["subject"], "Une donnée pour {{companyName}}")
        leads = [c for m, ch, c in self.appels if ch == "leads"]
        self.assertEqual([l["email"] for l in leads], ["b@b.exemple.fr"])
        etat = self.lire_cibles()
        self.assertEqual(etat["https://b.exemple.fr/actu"]["statut"], "en_campagne")
        self.assertEqual(etat["https://a.exemple.fr/top"]["statut"], "prete")


class VariablesDuLead(unittest.TestCase):
    def test_vars_de_la_note_et_de_la_colonne(self):
        c = {"note": 'chercher l\'auteur ; vars={"titre": "Le guide", "preuve": "12 ans"} ; fin',
             "variables": '{"preuve": "Top 20"}'}
        self.assertEqual(h.lire_vars(c), {"titre": "Le guide", "preuve": "Top 20"})
        self.assertEqual(h.lire_vars({"note": "vars={cassé"}), {})
        self.assertEqual(h.lire_vars({"variables": 'vars={"x": 1}'}), {"x": "1"})

    def test_mapping_des_champs(self):
        c = _cible("https://blog.exemple.fr/meilleures-agences", "liste",
                   vars_={"liste": "Les meilleures agences", "titre": "T", "preuve": "P", "rubrique": "R",
                          "episode": "E", "nom_site": "Blog Exemple", "page": "exemple.fr/cas-clients/"})
        l = h.lead_pour(c, {"email": "redac@blog.exemple.fr", "prenom": "Camille"})
        self.assertEqual(l["first_name"], "Camille")
        self.assertEqual(l["company_name"], "Blog Exemple")          # le nom du site, pas le domaine
        cv = l["custom_variables"]
        self.assertEqual(cv["page_cible"], "https://blog.exemple.fr/meilleures-agences")
        self.assertEqual(cv["notre_page"], "exemple.fr/cas-clients/")
        self.assertEqual(cv["page"], "exemple.fr/cas-clients/")      # {{page}} = notre page
        for k in ("liste", "titre", "preuve", "rubrique", "episode", "accroche"):
            self.assertTrue(cv[k])
        self.assertNotIn("nom_site", cv)
        self.assertTrue(all(isinstance(v, str) for v in cv.values()))
        sans_nom = h.lead_pour(_cible("https://x.exemple.fr/p", "media", vars_={}), "x@x.exemple.fr")
        self.assertNotIn("company_name", sans_nom)                    # jamais le domaine à la place

    def test_variables_de_la_sequence(self):
        self.assertEqual(h.variables_sequence(SEQ_LISTE), {"liste", "firstName", "preuve", "page"})
        self.assertEqual(h.variables_sequence([{"corps": "{{RANDOM | a | b}} {{ accountSignature }}"}]), set())


class AucunTrou(_Projet):
    def test_lead_incomplet_reste_a_quai(self):
        (self.hs / "sequences" / "liste.json").write_text(json.dumps(SEQ_LISTE), encoding="utf-8")
        self.cibles([_cible("https://a.exemple.fr/top", "liste", vars_={"liste": "Top", "preuve": "p",
                                                                         "page": "exemple.fr/x/"}),
                     _cible("https://c.exemple.fr/top", "liste", vars_={"liste": "Top", "page": "exemple.fr/x/"})])
        self.contacts([{"cle": "a.exemple.fr", "email": "a@a.exemple.fr", "prenom": "Alex"},
                       {"cle": "c.exemple.fr", "email": "c@c.exemple.fr", "prenom": ""}])
        code, sortie = self.lancer(h.cmd_instantly, campagne="hors-site liste", creer=True, activer=False,
                                   type="liste")
        self.assertEqual(code, 0)
        leads = [c for m, ch, c in self.appels if ch == "leads"]
        self.assertEqual([l["email"] for l in leads], ["a@a.exemple.fr"])
        self.assertFalse(any("_manque" in l for l in leads))
        rapport = h.lire(self.hs / "a-completer.csv")
        self.assertEqual([(r["domaine"], r["manque"]) for r in rapport], [("c.exemple.fr", "firstName, preuve")])
        self.assertNotIn("c@c.exemple.fr", (self.hs / "a-completer.csv").read_text(encoding="utf-8"))
        self.assertEqual(self.lire_cibles()["https://c.exemple.fr/top"]["statut"], "prete")
        self.assertIn("1 à compléter", sortie)

    def test_manquantes(self):
        lead = {"email": "x@exemple.fr", "first_name": "Ana", "custom_variables": {"titre": " "}}
        self.assertEqual(h.variables_manquantes(lead, {"firstName", "titre", "companyName"}), ["companyName", "titre"])


class StatutsJamaisPousses(_Projet):
    def test_payant_ecartee_a_enrichir(self):
        lignes = [_cible(f"https://{s}.exemple.fr/p", "liste", statut=s, vars_={}) for s in
                  ("payant", "ecartee", "a-enrichir", "a_enrichir")]
        lignes.append(_cible("https://ok.exemple.fr/p", "liste", vars_={}))
        self.cibles(lignes)
        self.contacts([{"cle": h.domaine(l["url"]), "email": f"x@{h.domaine(l['url'])}"} for l in lignes])
        leads = h.leads_instantly(h.lire(self.hs / "cibles.csv"), h.lire_contacts(self.racine))
        self.assertEqual([l["website"] for l in leads], ["https://ok.exemple.fr/p"])
        _, sortie = self.lancer(h.cmd_instantly, campagne="c", creer=False, activer=False, type="")
        self.assertIn("payant 1, ecartee 1, a-enrichir 2", sortie)

    def test_contact_payant_ne_recoit_plus_rien(self):
        cibles = [_cible("https://s.exemple.fr/a", "liste", statut="payant"),
                  _cible("https://s.exemple.fr/b", "invite")]
        self.assertEqual(h.leads_instantly(cibles, {"s.exemple.fr": "r@s.exemple.fr"}), [])

    def test_ecrire_garde_les_colonnes_ajoutees(self):
        ligne = dict(_cible("https://a.exemple.fr/p", "media"), variables='{"nom_site": "A"}')
        self.cibles([ligne], champs=CHAMPS + ["variables"])
        h.ecrire(self.hs / "cibles.csv", h.lire(self.hs / "cibles.csv"), CHAMPS)
        self.assertEqual(h.lire(self.hs / "cibles.csv")[0]["variables"], '{"nom_site": "A"}')


class DelaiDeRelance(unittest.TestCase):
    def test_delai_porte_par_l_etape_precedente(self):
        etapes = h.corps_campagne("c", ["b@exemple.fr"], 15, SEQ_LISTE)["sequences"][0]["steps"]
        self.assertEqual([(e["delay"], e["delay_unit"]) for e in etapes], [(7, "days"), (0, "days")])
        self.assertEqual(len(etapes), 2)
        self.assertEqual(h.SEQUENCE_DEFAUT[1]["delai"], 7)
        self.assertEqual(h.variables_sequence(h.SEQUENCE_DEFAUT), {"accroche"})


def _email(id_, lead, texte="", html="", auto=None, date="2026-12-22T10:00:00Z"):
    corps = {"text": texte} if texte else {"html": html}
    return {"id": id_, "lead": lead, "from_address_email": lead, "body": corps, "is_auto_reply": auto,
            "timestamp_email": date, "campaign_id": "camp-1", "ue_type": 2}


class Classement(unittest.TestCase):
    def test_classes(self):
        cas = {
            "Oui, avec plaisir ! Envoyez-moi la fiche.": "positive",
            "Bonjour, nos articles sponsorisés sont à 350 € HT.": "prix",
            "Merci, mais nous ne sommes pas intéressés.": "non",
            "Je suis absente jusqu'au 5 janvier.": "absence",
            "Je ne gère plus le blog, merci d'écrire à ma collègue de la rédaction.": "renvoi",
            "Possible, sous réserve d'un contenu inédit.": "conditions",
            "Reçu.": "a_lire",
            "Sounds good, send it over": "positive",
            "What is your budget? Our fee for a sponsored placement is 200": "prix",
        }
        for texte, classe in cas.items():
            self.assertEqual(h.classer_reponse(texte), classe, texte)
        self.assertEqual(h.classer_reponse("Oui", auto=True), "absence")

    def test_message_cite_ignore(self):
        e = _email("1", "x@exemple.fr", texte="Volontiers.\n\nLe lun. 21 déc. 2026, Expéditeur a écrit :\n"
                                              "> Si ce n'est pas le bon moment, aucun souci. Tarif ?")
        self.assertEqual(h.texte_reponse(e), "Volontiers.")
        e = _email("2", "x@exemple.fr", html="<div>Non merci</div><blockquote>Votre offre 300 €</blockquote>")
        self.assertEqual(h.classer_reponse(h.texte_reponse(e)), "non")


class Reponses(_Projet):
    def setUp(self):
        super().setUp()
        self.cibles([_cible("https://ok.exemple.fr/top", "liste", statut="en_campagne", campagne="hors-site 12",
                            vars_={"liste": "Top agences", "notre_page": "exemple.fr/cas/"}),
                     _cible("https://pay.exemple.fr/p", "invite", statut="en_campagne", campagne="hors-site 12"),
                     _cible("https://no.exemple.fr/p", "media", statut="en_campagne", campagne="hors-site 12"),
                     _cible("https://abs.exemple.fr/p", "media", statut="en_campagne", campagne="hors-site 12"),
                     _cible("https://fin.exemple.fr/p", "media", statut="obtenue", campagne="hors-site 12")])
        self.contacts([{"cle": "https://ok.exemple.fr/top", "email": "Marie.Dupont@ok.exemple.fr", "prenom": "Marie"},
                       {"cle": "pay.exemple.fr", "email": "redac@pay.exemple.fr"}])
        recus = [_email("e1", "marie.dupont@ok.exemple.fr", "Oui, avec plaisir, envoyez la fiche. Marie Dupont"),
                 _email("e2", "redac@pay.exemple.fr", "Nos tribunes sont payantes : 400 euros."),
                 _email("e3", "chef@no.exemple.fr", "Non merci."),
                 _email("e4", "x@abs.exemple.fr", "Je suis absent, de retour le 4 janvier.", auto=1),
                 _email("e5", "y@fin.exemple.fr", "Non merci.")]
        pages = {"": {"items": recus[:3], "next_starting_after": "e3"}, "e3": {"items": recus[3:]}}

        def emails(chemin):
            q = h.urllib.parse.parse_qs(h.urllib.parse.urlparse(chemin).query)
            self.assertEqual(q["email_type"], ["received"])
            self.assertEqual(q["campaign_id"], ["camp-1"])
            return pages[q.get("starting_after", [""])[0]]
        self.reponses_api = {"campaigns?": {"items": [{"id": "camp-1", "name": "hors-site 12"},
                                                      {"id": "autre", "name": "hors-site 12 bis"}]},
                             "emails?": emails}

    def test_lit_classe_met_a_jour_et_n_envoie_rien(self):
        code, _ = self.lancer(h.cmd_reponses, campagne=None, depuis="", lot="2026-12-25")
        self.assertEqual(code, 0)
        self.assertTrue(all(m == "GET" for m, _, _ in self.appels))          # rien n'est envoyé
        self.assertFalse(any("reply" in ch for _, ch, _ in self.appels))
        etat = self.lire_cibles()
        self.assertEqual(etat["https://ok.exemple.fr/top"]["statut"], "accepte")
        self.assertEqual(etat["https://pay.exemple.fr/p"]["statut"], "payant")
        self.assertEqual(etat["https://no.exemple.fr/p"]["statut"], "refusee")
        self.assertEqual(etat["https://abs.exemple.fr/p"]["statut"], "en_campagne")
        self.assertEqual(etat["https://fin.exemple.fr/p"]["statut"], "obtenue")   # jamais dégradée
        lot = (self.hs / "lot-reponses-2026-12-25.md").read_text(encoding="utf-8")
        for interdit in ("@", "Marie", "Dupont"):
            self.assertNotIn(interdit, lot)
        self.assertIn("| ok.exemple.fr | positive | accepte |", lot)
        self.assertIn("| pay.exemple.fr | prix | payant |", lot)
        self.assertIn("Top agences", lot)                                    # brouillon de la positive
        self.assertIn("exemple.fr/cas/", lot)
        self.assertEqual(lot.count("```text"), 1)                            # un brouillon : la seule positive
        prive = h.lire(h.dossier_prive(self.racine) / "reponses-hors-site.csv")
        self.assertEqual(len(prive), 5)

    def test_deuxieme_passage_ne_relit_pas(self):
        self.lancer(h.cmd_reponses, campagne=None, depuis="", lot="2026-12-25")
        code, sortie = self.lancer(h.cmd_reponses, campagne=None, depuis="", lot="2026-12-25")
        self.assertEqual(code, 0)
        self.assertIn("0 réponse(s) nouvelle(s)", sortie)
        data = json.loads((self.hs / "lot-reponses-2026-12-25.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data), 5)

    def test_payant_jamais_relance(self):
        self.lancer(h.cmd_reponses, campagne=None, depuis="", lot="2026-12-25")
        cibles = h.lire(self.hs / "cibles.csv")
        cibles.append(_cible("https://pay.exemple.fr/autre", "liste"))
        self.assertEqual(h.leads_instantly(cibles, h.lire_contacts(self.racine)), [])

    def test_vendredi(self):
        self.assertEqual(h.vendredi(h.dt.date(2026, 12, 21)).isoformat(), "2026-12-25")
        self.assertEqual(h.vendredi(h.dt.date(2026, 12, 25)).isoformat(), "2026-12-25")
