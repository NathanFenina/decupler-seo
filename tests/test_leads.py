import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import leads as ld  # noqa: E402

EXPORT = [
    {"N°": "1", "1er contact": "08/10/2026", "Nom": "Jean Test", "WhatsApp / email": "+33 6",
     "Source (page ou canal)": "ChatGPT", "Statut": "Perdu ?", "Notes": "x"},
    {"N°": "2", "1er contact": "10/2026", "Nom": "B", "WhatsApp / email": "b@x.fr",
     "Source (page ou canal)": "Page création de société", "Statut": "En qualification"},
    {"N°": "3", "1er contact": "13/11/2026", "Nom": "C", "WhatsApp / email": "c@x.fr",
     "Source (page ou canal)": "Formulaire contact", "Statut": "Pas un lead"},
    {"N°": "4", "1er contact": "14/11/2026", "Nom": "D", "WhatsApp / email": "",
     "Source (page ou canal)": "Bouton WhatsApp", "Statut": "Signé", "Montant": "4 500 €"},
]


class TestLeads(unittest.TestCase):
    def test_conversion_sans_donnee_personnelle(self):
        sortie = ld.convertir(EXPORT)
        self.assertEqual(len(sortie), 3)  # « pas un lead » écarté
        texte = repr(sortie)
        for interdit in ("Jean", "+33", "b@x.fr"):
            self.assertNotIn(interdit, texte)
        self.assertEqual(set(sortie[0]), set(ld.CHAMPS))

    def test_sources_statuts_dates(self):
        a, b, d = ld.convertir(EXPORT)
        self.assertEqual((a["source"], a["statut"], a["date"]), ("ia", "perdu", "2026-10-08"))
        self.assertEqual((b["source"], b["page"], b["statut"], b["date"]), ("site", "création de société", "qualifie", "2026-10"))
        self.assertEqual((d["source"], d["statut"], d["montant"]), ("whatsapp", "signe", "4500"))

    def test_resume(self):
        r = ld.resume(ld.convertir(EXPORT))
        self.assertEqual((r["total"], r["signes"], r["montant_signe"]), (3, 1, 4500.0))


if __name__ == "__main__":
    unittest.main()
