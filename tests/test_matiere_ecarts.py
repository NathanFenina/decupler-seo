import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import matiere  # noqa: E402
import retours  # noqa: E402


def test_identifiants_et_extraits():
    assert matiere.prochain_id([]) == "M001"
    assert matiere.prochain_id([{"id": "M009"}, {"id": "x"}]) == "M010"
    texte = "On a signé en mars. La facture électronique nous inquiète. Le reste va bien."
    e = matiere.extraits(texte, "FACTURE", contexte=1)
    assert e == ["On a signé en mars. La facture électronique nous inquiète. Le reste va bien."]


def test_ecarts_entre_versions():
    avant = "<p>Notre agence est la meilleure.</p><p>Nous livrons en deux semaines.</p><p>Contactez-nous.</p>"
    apres = "Nous livrons en deux semaines. Premier livrable sous 14 jours, audit compris. Contactez-nous."
    e = retours.ecarts(avant, apres)
    assert "Notre agence est la meilleure." in e["supprimees"]
    assert "Premier livrable sous 14 jours, audit compris." in e["ajoutees"]
    assert e["reecrites"] == []
