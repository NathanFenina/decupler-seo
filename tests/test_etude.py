import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import etude  # noqa: E402

MARQUES = [{"nom": "Alpha", "domaine": "alpha.com"}, {"nom": "Beta", "domaine": "beta.fr"},
           {"nom": "Gamma", "domaine": "gamma.io"}]
LIGNES = [
    {"prompt": "meilleur crm", "silo": "crm", "moteur": "openai", "concurrents_nommes": "Alpha, Beta",
     "sources": "comparatif.fr", "pages": "https://comparatif.fr/meilleurs-crm | https://www.gamma.io/blog/crm",
     "requetes_web": "crm pme rgpd hébergement | alpha vs beta tarifs 2026"},
    {"prompt": "meilleur crm", "silo": "crm", "moteur": "claude", "concurrents_nommes": "Alpha",
     "sources": "", "pages": "https://alpha.com/pricing", "requetes_web": "alpha pricing official"},
]


class TestEtude(unittest.TestCase):
    def test_marques_nommees_et_lues(self):
        tab = {m["marque"]: m for m in etude.marques_vs_lectures(LIGNES, MARQUES)}
        self.assertEqual((tab["Alpha"]["nommee"], tab["Alpha"]["site_lu"], tab["Alpha"]["nommee_et_lue"]), (2, 1, 1))
        self.assertEqual((tab["Beta"]["nommee"], tab["Beta"]["site_lu"]), (1, 0))
        self.assertEqual([m["marque"] for m in etude.lues_jamais_nommees(list(tab.values()))], ["Gamma"])
        self.assertEqual([m["marque"] for m in etude.nommees_jamais_lues(list(tab.values()))], ["Beta"])

    def test_themes_et_pages(self):
        th = etude.themes_requetes(LIGNES, MARQUES)
        self.assertEqual(th["prix"], 2)
        self.assertEqual(th["conformité"], 1)
        self.assertEqual(th["nominatif"], 1)
        self.assertEqual(etude.pages_par_reponse(LIGNES), 1.5)

    def test_rapport_sans_invention(self):
        txt = etude.rapport(LIGNES, MARQUES, "CRM", "2026-12-19")
        self.assertIn("2 réponses", txt)
        self.assertIn("Limites", txt)
        self.assertIn("Gamma : site lu dans 1 réponses", txt)
        self.assertNotIn("—", txt)


if __name__ == "__main__":
    unittest.main()
