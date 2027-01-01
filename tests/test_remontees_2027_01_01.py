"""Remontées du 01/01/2027 : CTA sur HTML minifié, type « conversion », transitions EN/AR."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import autopilote  # noqa: E402
import copywriting  # noqa: E402
import journal  # noqa: E402
import onpage_score  # noqa: E402


class Remontees20270101(unittest.TestCase):
    def test_cta_de_fin_de_page_sur_html_minifie(self):
        corps = "<p>" + " ".join(["Vous trouvez ici une phrase utile pour vous."] * 80) + "</p>"
        brut = ('<html><body><a class="btn" href="#">Demander un devis</a>' + corps + corps
                + '<a class="btn cta" href="#">Demandez votre devis</a></body></html>')
        res = copywriting.mesurer(copywriting.texte_html(brut), brut)
        self.assertIn("en fin de page : oui", res["criteres"]["appels_a_l_action"]["mesure"])

    def test_type_conversion_accepte(self):
        self.assertIn("conversion", journal.TYPES)
        self.assertEqual(journal.NIVEAUX["conversion"], "validation")
        self.assertIn("conversion", journal.SKILL_PAR_TYPE)
        self.assertIn("conversion", autopilote.TYPES_JOURNAL)

    def test_transitions_anglaises_et_arabes(self):
        self.assertTrue(onpage_score._TRANSITIONS.search("however, the fee is fixed"))
        self.assertTrue(onpage_score._TRANSITIONS.search(onpage_score.sans_accents("لكن الرسوم ثابتة")))
        self.assertTrue(onpage_score._TRANSITIONS.search(onpage_score.sans_accents("Ensuite, vous signez")))


if __name__ == "__main__":
    unittest.main()
