"""Formule vendue (SOP 22) et porte du barème (agent seo-relecteur-bareme)."""

import csv
import datetime as dt
import json
import os
import sys
import unittest
from pathlib import Path

from _outils import DossierIsole, lancer, SCRIPTS

sys.path.insert(0, str(SCRIPTS))
import bareme  # noqa: E402
import formule  # noqa: E402

GABARIT = (Path(SCRIPTS).parent / "templates" / "pilotage.html").read_text(encoding="utf-8")
CONFIG_PERF = """formule:
  nom: performance
  pages_par_semaine: 4
  reddit_quora_par_semaine: 2
  articles_invites_par_mois: 2
  avis_mensuel: true
  etude_trimestrielle: true
  rappel_video: true
  linkedin: off
  non_applicable: []
pilotage:
  proprietaire: Paul
  projet_id: atlas
cycle:
  pages_neuves_par_semaine_max: 6
"""


class ConfigIsolee(DossierIsole):
    """Les fonctions lisent la config du dossier courant : on s'y place le temps du test."""

    def setUp(self):
        super().setUp()
        self._avant = os.getcwd()
        os.chdir(self.dossier)
        self._env = os.environ.pop("SEO_DECUPLER_CONFIG", None), os.environ.pop("SEO_DECUPLER_PROJET", None)

    def tearDown(self):
        os.chdir(self._avant)
        for cle, v in zip(("SEO_DECUPLER_CONFIG", "SEO_DECUPLER_PROJET"), self._env):
            if v is not None:
                os.environ[cle] = v
        super().tearDown()


class TestFormuleReglages(ConfigIsolee):
    def test_sans_bloc_formule_rien_ne_change(self):
        self.ecrire("decupler-seo.config.yml", "cycle:\n  pages_neuves_par_semaine_max: 3\n")
        r = formule.reglages()
        self.assertFalse(r["active"])
        self.assertEqual(formule.gestes(r, dt.date(2027, 1, 1)), [])
        self.assertEqual(formule.plafond_pages_neuves(), 3)

    def test_valeurs_prudentes_par_defaut(self):
        self.ecrire("decupler-seo.config.yml", "formule:\n  nom: performance\n")
        r = formule.reglages()
        self.assertTrue(r["active"])
        self.assertEqual((r["pages_par_semaine"], r["pages_par_mois"], r["linkedin"]), (4, 16, "off"))
        self.assertEqual(r["proprietaire"], "propriétaire")

    def test_plafond_suit_la_formule(self):
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF)
        self.assertEqual(formule.plafond_pages_neuves(), 4)

    def test_nom_inconnu_inactif(self):
        self.ecrire("decupler-seo.config.yml", "formule:\n  nom: aucune\n")
        self.assertFalse(formule.reglages()["active"])

    def test_gestes_selon_le_jour(self):
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF)
        r = formule.reglages()
        semaine = [g["etape"] for g in formule.gestes(r, dt.date(2027, 1, 15))]
        self.assertEqual(semaine, ["formule-communautes", "formule-compteur"])
        janvier = [g["etape"] for g in formule.gestes(r, dt.date(2027, 1, 1))]
        for e in ("formule-articles-invites", "formule-avis", "formule-video", "formule-etude"):
            self.assertIn(e, janvier)
        fevrier = [g["etape"] for g in formule.gestes(r, dt.date(2027, 2, 5))]
        self.assertNotIn("formule-etude", fevrier)
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF.replace("  non_applicable: []", "  etude_mois: [3, 6, 9, 12]"))
        r = formule.reglages()
        self.assertNotIn("formule-etude", [g["etape"] for g in formule.gestes(r, dt.date(2027, 1, 1))])
        self.assertIn("formule-etude", [g["etape"] for g in formule.gestes(r, dt.date(2027, 3, 5))])
        self.assertEqual(formule.cibles_du_mois(r, "2027-03")["etude"], 1)
        self.assertNotIn("formule-linkedin", janvier)
        self.assertIn("--qui Paul", formule.gestes(r, dt.date(2027, 1, 15))[0]["quoi"])

    def test_non_applicable_retire_le_geste_et_la_cible(self):
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF.replace("non_applicable: []", "non_applicable: [reddit_quora, video]"))
        r = formule.reglages()
        etapes = [g["etape"] for g in formule.gestes(r, dt.date(2027, 1, 1))]
        self.assertNotIn("formule-communautes", etapes)
        self.assertNotIn("formule-video", etapes)
        self.assertEqual(formule.cibles_du_mois(r, "2027-01")["reddit_quora"], 0)

    def test_autopilote_prend_le_rythme_de_la_formule(self):
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF + "autopilote:\n  pages_neuves_semaine: 3\n")
        import autopilote as ap
        r = ap.reglages()
        self.assertEqual(r["pages_neuves_semaine"], 4)
        t = ap.taches("lancement", r, {}, dt.date(2027, 1, 1), 0)
        etapes = [x["etape"] for x in t]
        self.assertIn("bareme", etapes)
        self.assertIn("formule-avis", etapes)
        self.assertIn("Jusqu'à 4 page(s)", next(x for x in t if x["etape"] == "contenu")["quoi"])


class TestFormuleCompteur(ConfigIsolee):
    def test_compteur_cible_sortis_et_attente(self):
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF)
        r = formule.reglages()
        journal = [
            {"date": "2027-01-08", "type": "reddit_quora", "titre": "fil 1", "lien": "https://r/1", "statut": "publie"},
            {"date": "2027-01-08", "type": "reddit_quora", "titre": "fil 2", "lien": "https://r/2", "statut": "pret"},
            {"date": "2027-01-08", "type": "page", "titre": "Page A", "lien": "https://site/a/", "statut": "pret"},
            {"date": "2026-12-30", "type": "page", "titre": "Page ancienne", "lien": "https://site/z/", "statut": "pret"},
        ]
        modifs = [{"date": "2027-01-09", "type": "page-neuve", "url": "https://site/a"},
                  {"date": "2027-01-10", "type": "page-neuve", "url": "https://site/b"}]
        c = formule.compter(r, "2027-01", journal, modifs)
        lignes = {l["type"]: l for l in c["lignes"]}
        self.assertEqual((lignes["page"]["sortis"], lignes["page"]["cible"]), (2, 16))
        self.assertEqual((lignes["reddit_quora"]["sortis"], lignes["reddit_quora"]["cible"]), (2, 8))
        self.assertEqual(lignes["reddit_quora"]["attend_proprietaire"], 1)
        self.assertEqual(lignes["etude"]["cible"], 1)
        texte = formule.ligne_bilan(c)
        self.assertTrue(texte.startswith("Pilote Performance 2027-01 : pages neuves 2/16"))
        self.assertIn("Attend Paul : 1 réponses Reddit ou Quora (poster depuis son compte)", texte)

    def test_noter_puis_compteur_dans_semaine(self):
        self.ecrire("decupler-seo.config.yml", CONFIG_PERF)
        mois = dt.date.today().strftime("%Y-%m")
        for args in (["--type", "article_invite", "--titre", "Média X", "--statut", "pret"],
                     ["--type", "article_invite", "--titre", "Média X", "--statut", "envoye"]):
            self.assertEqual(lancer("formule.py", "noter", *args, cwd=self.dossier).returncode, 0)
        with open(self.dossier / "journal" / "formule.csv", encoding="utf-8") as f:
            self.assertEqual([l["statut"] for l in csv.DictReader(f)], ["envoye"])
        self.ecrire("donnees/semaine.json", json.dumps({"mois": mois, "synthese": "Pilote ancien\nAutre ligne"}))
        r = lancer("formule.py", "compteur", "--dans", "donnees/semaine.json", cwd=self.dossier)
        self.assertEqual(r.returncode, 0, r.stderr)
        synthese = json.loads((self.dossier / "donnees/semaine.json").read_text(encoding="utf-8"))["synthese"]
        self.assertIn("articles invités 1/2", synthese)
        self.assertNotIn("Pilote ancien", synthese)
        self.assertIn("Autre ligne", synthese)


class TestBaremeChiffres(unittest.TestCase):
    def test_chiffres_qui_affirment_un_fait(self):
        t = "En 2026, 40 clients ont gagné 35 % de clics en 3 mois. Les 3 étapes. Sous 72 h. 1 500 pages."
        self.assertEqual([v for _, v in bareme.chiffres_du_texte(t)], ["40", "35", "3", "72", "1500"])

    def test_absents_de_faits(self):
        t = "40 clients, 35 % de clics, 1 500 pages, note 4,6 sur 5 avis."
        faits = "- 40 clients (CRM, 01/12/2026)\n- 1 500 pages indexées\n- 4,6 sur Google"
        self.assertEqual(bareme.chiffres_absents(t, faits), ["35 %", "5 avis"])

    def test_question_fermee(self):
        self.assertEqual(bareme.question_fermee("Peut-on nommer le client"), "Peut-on nommer le client ?")
        with self.assertRaises(SystemExit):
            bareme.question_fermee("Quel est le nombre de clients ?")

    def test_decision_et_tours(self):
        self.assertEqual(bareme.decider([], [], 1, 2), "passe")
        self.assertEqual(bareme.decider([], ["q ?"], 1, 2), "en attente")
        self.assertEqual(bareme.decider(["humanisation"], [], 1, 2), "ne passe pas")
        self.assertEqual(bareme.decider(["humanisation"], [], 2, 2), "ne part pas")
        lignes = [{"page": "/a/", "decision": "ne passe pas"}, {"page": "/b", "decision": "ne passe pas"}]
        self.assertEqual(bareme.tour_suivant(lignes, "/a"), 2)
        self.assertEqual(bareme.tour_suivant(lignes + [{"page": "/a", "decision": "passe"}], "/a"), 1)


class TestBaremePasser(DossierIsole):
    PAGE = ("<!doctype html><html><head><title>Agence SEO B2B : méthode en cinq étapes pour éditeurs</title>"
            "<meta name=\"description\" content=\"Une agence SEO B2B pour les éditeurs de logiciels : méthode, "
            "preuves et étapes pour gagner des demandes qualifiées depuis Google et les IA.\"></head>"
            "<body><h1>Agence SEO B2B</h1><p>Nous suivons 40 clients ; 55 % gagnent des clics en 6 mois.</p></body></html>")

    def test_deux_tours_puis_la_page_ne_part_pas(self):
        self.ecrire("decupler-seo.config.yml", "pilotage:\n  proprietaire: Paul\n  projet_id: atlas\n")
        self.ecrire("memoire/faits.md", "- 40 clients (CRM, 01/12/2026)\n")
        self.ecrire("page.html", self.PAGE)
        r = lancer("bareme.py", "passer", "page.html", "agence seo b2b", "--challenger", "egalite", "--json", cwd=self.dossier)
        self.assertEqual(r.returncode, 1, r.stderr)
        sortie = json.loads(r.stdout)
        etapes = [e["etape"] for e in sortie["etapes"]]
        self.assertEqual(etapes, ["controle_contenu --strict", "humanisation", "scores_page", "challenger SERP",
                                  "chiffres dans faits.md"])
        self.assertTrue(any("55 %" in q["question"] for q in sortie["questions"]))
        self.assertIn("--qui Paul", sortie["commandes_questions"][0])
        r = lancer("bareme.py", "passer", "page.html", "agence seo b2b", "--challenger", "egalite", cwd=self.dossier)
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertIn("page.html", (self.dossier / "rapports" / "a-valider.md").read_text(encoding="utf-8"))

    def test_questions_ajoutees_au_lot(self):
        self.ecrire("decupler-seo.config.yml", "pilotage:\n  proprietaire: Paul\n")
        self.ecrire("memoire/faits.md", "- 40 clients\n- 55 %\n- 6 mois\n")
        self.ecrire("page.html", self.PAGE)
        self.ecrire("tableau.html", GABARIT)
        r = lancer("bareme.py", "passer", "page.html", "agence seo b2b", "--challenger", "bat", "--question",
                   "Peut-on nommer le client A dans le cas", "--lot", "2027-01-08", "--html", "tableau.html",
                   "--projet-id", "atlas", "--json", cwd=self.dossier)
        sortie = json.loads(r.stdout)
        self.assertEqual(sortie["questions_ajoutees_au_lot"], 1, r.stderr)
        e = lancer("pilotage.py", "etat", "--html", "tableau.html", "--projet-id", "atlas", "--toutes", "--json",
                   cwd=self.dossier)
        self.assertIn("Question : Peut-on nommer le client A dans le cas ?", e.stdout)
        self.assertIn("Paul", e.stdout)


if __name__ == "__main__":
    unittest.main()
