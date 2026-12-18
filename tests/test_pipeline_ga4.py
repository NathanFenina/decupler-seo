"""Chaîne prompt → leads (pipeline.py), GA4 (ga4.py), segments regex (gsc.py)."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ga4  # noqa: E402
import gsc  # noqa: E402
import pipeline  # noqa: E402
import share_of_model as som  # noqa: E402
import suivi  # noqa: E402

H = {"ctr_attendu": 0.03, "taux_conversion": 0.02, "taux_signature": 0.25, "panier_moyen": 4000.0}


class TestGA4(unittest.TestCase):
    def test_familles(self):
        self.assertEqual(ga4.famille_source("chatgpt.com", "referral"), "ia")
        self.assertEqual(ga4.famille_source("perplexity.ai", "referral", "Referral"), "ia")
        self.assertEqual(ga4.famille_source("gemini.google.com", "referral"), "ia")
        self.assertEqual(ga4.famille_source("google", "organic", "Organic Search"), "google")
        self.assertEqual(ga4.famille_source("google", "cpc", "Paid Search"), "autre")
        self.assertEqual(ga4.famille_source("lnkd.in", "referral"), "linkedin")
        self.assertEqual(ga4.famille_source("bing", "organic"), "moteurs")
        self.assertEqual(ga4.famille_source("(direct)", "(none)", "Direct"), "direct")
        self.assertEqual(ga4.famille_source("newsletter", "email", "AI Assistant"), "ia")

    def test_regex_ia_sans_faux_positif(self):
        self.assertIsNone(ga4._IA.search("youtube.com"))
        self.assertIsNone(ga4._IA.search("mygemini-shop.fr"))

    def test_synthese_leads_par_page_et_source(self):
        familles = ga4.EVENEMENTS_DEFAUT
        leads = [
            {"eventName": "generate_lead", "landingPage": "/greffe/", "sessionSource": "chatgpt.com",
             "sessionMedium": "referral", "sessionPrimaryChannelGroup": "Referral", "eventCount": "2"},
            {"eventName": "click_whatsapp", "landingPage": "/greffe/", "sessionSource": "google",
             "sessionMedium": "organic", "sessionPrimaryChannelGroup": "Organic Search", "eventCount": "3"},
            {"eventName": "page_view", "landingPage": "/x/", "sessionSource": "google",
             "sessionMedium": "organic", "sessionPrimaryChannelGroup": "Organic Search", "eventCount": "99"},
        ]
        r = ga4.synthese([], [], leads, [{"eventName": "generate_lead", "eventCount": "2"}], familles, "a", "b")
        self.assertEqual(r["leads_par_page"]["/greffe/"]["formulaire"], 2)
        self.assertEqual(r["leads_par_page"]["/greffe/"]["appel"], 3)
        self.assertEqual(r["leads_par_page"]["/greffe/"]["par_source"], {"ia": 2, "google": 3})
        self.assertNotIn("/x/", r["leads_par_page"])
        self.assertIn("rdv", r["familles_sans_evenement"])

    def test_fenetre_mois(self):
        self.assertEqual(ga4.fenetre_mois("2025-02"), ("2025-02-01", "2025-02-28"))
        self.assertEqual(ga4.fenetre_mois("2025-12")[1], "2025-12-31")


class TestSegmentsGSC(unittest.TestCase):
    def test_marque_variantes_sans_echappement_d_espace(self):
        rx = gsc.regex_marque(["Atlas Conseil", "ab"])
        self.assertEqual(rx, "(atlas conseil|atlasconseil)")
        self.assertNotIn("\\ ", rx)

    def test_filtres(self):
        f = gsc.filtre_segment("hors-marque", ["atlas"])
        self.assertEqual(f[0]["operator"], "excludingRegex")
        self.assertTrue(re.search(gsc.REGEX_QUESTIONS, "combien coute une greffe"))
        self.assertTrue(re.search(gsc.REGEX_LONGUES, "quelle est la meilleure clinique de greffe de cheveux en turquie"))
        self.assertFalse(re.search(gsc.REGEX_LONGUES, "greffe cheveux prix"))
        with self.assertRaises(gsc.ErreurGSC):
            gsc.filtre_segment("inconnu")


class TestFanOutObserve(unittest.TestCase):
    def test_analyser_garde_les_requetes(self):
        r = som.analyser({"texte": "x", "sources": [], "requetes": ["greffe prix", "greffe prix", "avis clinique"]},
                         "Atlas", "atlas-sante.fr")
        self.assertEqual(r["requetes"], "greffe prix | avis clinique")

    def test_repetitions_majorite(self):
        hist = [{"mois": "2026-12", "id": "P1", "moteur": "openai", "cite": "False", "nomme": v}
                for v in ("True", "True", "False")]
        out = suivi.comparer_prompts(hist, "2026-12")
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0]["present"])
        self.assertEqual(out[0]["taux"], 0.67)


class TestPipeline(unittest.TestCase):
    CARTO = [{"url": "https://atlas-sante.fr/greffe-cheveux-turquie", "mot_cle_principal": "greffe cheveux turquie",
              "mots_cles_secondaires": "prix greffe turquie; clinique greffe istanbul", "cluster": "greffe",
              "prompt_principal": "Quelle clinique choisir pour une greffe en Turquie ?", "volume": "10000"},
             {"url": "https://atlas-sante.fr/barbe/", "mot_cle_principal": "greffe barbe", "cluster": "barbe",
              "volume": "500"}]

    def test_chemin(self):
        self.assertEqual(pipeline.chemin("https://a.fr/b?x=1"), "/b/")
        self.assertEqual(pipeline.chemin("/b/"), "/b/")
        self.assertEqual(pipeline.chemin("b"), "/b/")
        self.assertEqual(pipeline.chemin(""), "")

    def test_chaine_complete(self):
        prompts = [{"id": "P001", "prompt": "Quelle clinique choisir pour une greffe en Turquie ?", "funnel": "BOFU",
                    "statut": "valide"}]
        releves = [{"id": "P001", "moteur": "openai", "nomme": "True", "cite": "False",
                    "sources": "concurrent.fr, atlas-sante.fr", "concurrents_nommes": "Concurrent",
                    "requetes_web": "greffe turquie prix | meilleure clinique istanbul"},
                   {"id": "P001", "moteur": "gemini", "nomme": "False", "cite": "False", "sources": "concurrent.fr"}]
        ga4_ = {"leads_par_page": {"/greffe-cheveux-turquie/": {"formulaire": 3, "rdv": 1, "appel": 0,
                                                                "par_source": {"ia": 1, "google": 3}}}}
        crm = [{"page": "https://atlas-sante.fr/greffe-cheveux-turquie/", "statut": "signe", "montant": "3900"}]
        l = pipeline.joindre(prompts, self.CARTO, releves, ga4_, crm, H)[0]
        self.assertEqual(l["page"], "/greffe-cheveux-turquie/")       # trouvée par le prompt principal
        self.assertEqual(l["mot_cle_principal"], "greffe cheveux turquie")
        self.assertEqual(l["cluster"], "greffe")
        self.assertEqual(l["fan_out_origine"], "observé")
        self.assertIn("meilleure clinique istanbul", l["fan_out"])
        self.assertEqual(l["presence"], 0.5)
        self.assertEqual(l["citation"], 0.0)
        self.assertAlmostEqual(l["leads_estimes"], 6.0)
        self.assertEqual(l["valeur_estimee"], 6000)
        self.assertEqual((l["leads_reels"], l["leads_ia_ga4"], l["signes"], l["ca_signe"]), (4, 1, 1, 3900))
        self.assertIn("jamais en source", l["action"])

    def test_actions(self):
        base = {"page": "/p/", "presence": 0.0, "citation": 0.0, "sources_top": [("a.fr", 3)],
                "leads_reels": 0, "leads_estimes": 0}
        self.assertIn("Absent partout", pipeline.action(base))
        self.assertIn("créer", pipeline.action({**base, "page": ""}))
        self.assertIn("Jamais mesuré", pipeline.action({**base, "presence": None}))
        self.assertIn("aucune demande", pipeline.action({**base, "presence": 0.8, "citation": 0.5, "leads_estimes": 2}))

    def test_fan_out_repli_sur_secondaires(self):
        fo, origine = pipeline.fan_out({}, [], self.CARTO[0])
        self.assertEqual(origine, "secondaires")
        self.assertEqual(fo, ["prix greffe turquie", "clinique greffe istanbul"])

    def test_proposer_liens_prefere_le_mot_rare(self):
        props = pipeline.proposer_liens([{"id": "P2", "prompt": "Peut-on faire une greffe de barbe ?"}], self.CARTO)
        self.assertEqual(props[0]["page_cible"], "/barbe/")
        self.assertEqual(pipeline.proposer_liens([{"id": "P3", "prompt": "x", "page_cible": "/y/"}], self.CARTO), [])

    def test_manques_et_tableau(self):
        lignes = pipeline.joindre([{"id": "P9", "prompt": "Rien à voir", "statut": "valide"}], [], [], None, [], H)
        m = pipeline.manques([{"id": "P9", "statut": "valide"}], lignes, None, False, [])
        texte = " ".join(m)
        for attendu in ("minimum", "sans page cible", "GA4", "leads.csv"):
            self.assertIn(attendu, texte)
        r = {"mois": "2026-12", "site": "x.fr", "marque": "X", "hypotheses": H, "lignes": lignes,
             "kpi": {"prompts": 1, "releves": 0, "presence": None, "citation": None, "par_moteur": {},
                     "part_de_voix": [("marque", 0.0)], "leads_estimes": 0, "valeur_estimee": 0,
                     "leads_reels_pages_suivies": 0, "ca_signe": 0},
             "leads_par_famille": {}, "sessions_par_famille": {}, "crm": {}, "crm_par_source": {},
             "sources_citees": [], "tendance": {"2026-11": {"openai": 0.2}, "2026-12": {"openai": 0.4}},
             "gsc": None, "manques": m}
        page = pipeline.tableau_html(r)
        self.assertIn("<svg", page)
        self.assertIn("prefers-color-scheme:dark", page)
        self.assertIn("Rien à voir", page)


if __name__ == "__main__":
    unittest.main()
