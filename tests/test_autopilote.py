"""Pilote automatique : phase, plan, contrôle du journal."""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import autopilote as ap  # noqa: E402

R = {"phase": "", "pages_neuves_semaine": 3, "propositions_max": 5, "impressions_page_min": 100,
     "autonomie": dict(ap.AUTONOMIE_DEFAUT)}


def site(clics, pages):
    return {"clics": clics, "impressions": sum(p["impressions"] for p in pages), "pages": pages,
            "pages_sitemap": len(pages)}


class TestPhase(unittest.TestCase):
    def test_sans_donnees_lancement(self):
        self.assertEqual(ap.calculer_phase({"impressions": None})[0], "lancement")
        self.assertEqual(ap.calculer_phase(None)[0], "lancement")

    def test_site_jeune(self):
        pages = [{"page": f"/p{i}", "impressions": 20, "position": 40} for i in range(40)]
        self.assertEqual(ap.calculer_phase(site(3, pages))[0], "lancement")

    def test_croissance_puis_maturite(self):
        pages = [{"page": f"/p{i}", "impressions": 500, "position": 9} for i in range(20)]
        self.assertEqual(ap.calculer_phase(site(300, pages))[0], "croissance")
        self.assertEqual(ap.calculer_phase(site(5000, pages))[0], "maturite")


class TestPlan(unittest.TestCase):
    def test_lancement_interdit_les_retouches_non_mesurables(self):
        pages = [{"page": "/a", "impressions": 300, "position": 8}] + \
                [{"page": f"/p{i}", "impressions": 5, "position": 50} for i in range(30)]
        t = ap.taches("lancement", R, site(10, pages), dt.date(2026, 12, 23), 0)
        etapes = [x["etape"] for x in t]
        self.assertIn("interdit", etapes)
        self.assertIn("autorite", etapes)
        qw = next(x for x in t if x["etape"] == "quick-wins")
        self.assertEqual(qw["pages"], ["/a"])
        self.assertNotIn("mensuel", etapes)

    def test_premier_passage_du_mois_ajoute_le_mensuel(self):
        t = ap.taches("croissance", R, site(300, []), dt.date(2027, 1, 1), 2)
        m = next(x for x in t if x["etape"] == "mensuel")
        self.assertIn("2026-12", m["quoi"])
        self.assertIn("pipeline.py", m["quoi"])

    def test_autonomie_de_la_config(self):
        r = {**R, "autonomie": {**R["autonomie"], "publication": "auto"}}
        t = ap.taches("lancement", r, {}, dt.date(2026, 12, 23), 0)
        self.assertEqual(next(x for x in t if x["etape"] == "contenu")["niveau"], "auto")


class TestJournal(unittest.TestCase):
    def test_types_et_retouches_non_mesurables(self):
        lignes = [
            {"id": "1", "date": "2026-12-20", "type": "title-meta-faq", "url": "https://x.fr/a"},
            {"id": "2", "date": "2026-12-20", "type": "title", "url": "https://x.fr/b", "impressions_avant": "4"},
            {"id": "3", "date": "2026-12-20", "type": "title", "url": "https://x.fr/c", "impressions_avant": "400"},
            {"id": "4", "date": "2026-12-01", "type": "bidon", "url": "https://x.fr/d"},
            {"id": "5", "date": "2026-12-20", "type": "page-neuve", "url": "https://x.fr/e"},
        ]
        pb = ap.controler_journal(lignes, "2026-12-17", {"https://x.fr/c"}, 100)
        self.assertEqual(len([x for x in pb if "#1" in x]), 1)
        self.assertTrue(any("#2" in x and "non mesurable" in x for x in pb))
        self.assertFalse(any("#3" in x or "#4" in x or "#5" in x for x in pb))


if __name__ == "__main__":
    unittest.main()
