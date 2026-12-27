"""La porte du barème note aussi les pages en arabe et en anglais (remontée Tasis du 27/12/2026)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import bareme  # noqa: E402
import copywriting  # noqa: E402
import onpage_score  # noqa: E402


class PorteMultilingue(unittest.TestCase):
    def test_milliers_a_l_anglaise(self):
        self.assertIn("15000", [n for _, n in bareme.chiffres_du_texte("a fine of 15,000 SAR")])
        self.assertEqual(bareme.normaliser("15,000", None), "15000")

    def test_decimale_francaise_inchangee(self):
        self.assertEqual(bareme.normaliser("2", "5"), "2.5")
        self.assertEqual([n for _, n in bareme.chiffres_du_texte("un taux de 2,5 %")], ["2.5"])

    def test_lecteur_et_auteur_en_anglais_et_en_arabe(self):
        self.assertTrue(copywriting.LECTEUR.search("Send us your documents"))
        self.assertTrue(copywriting.AUTEUR.search("we review your file"))
        self.assertTrue(copywriting.LECTEUR.search("أرسل مستنداتك إلينا"))
        self.assertFalse(copywriting.LECTEUR.search("فتح حساب في البنك"))
        self.assertTrue(copywriting.LECTEUR.search("Vous recevez un devis"))

    def test_jetons_arabes(self):
        self.assertTrue(onpage_score.jetons("تسجيل علامة تجارية"))


if __name__ == "__main__":
    unittest.main()
