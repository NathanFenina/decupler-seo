import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import firecrawl  # noqa: E402


def test_ordre_des_cles():
    env = {"FIRECRAWL_API_KEY_2": "b", "FIRECRAWL_API_KEY_10": "c", "FIRECRAWL_API_KEY_1": "a",
           "FIRECRAWL_API_KEY": "", "AUTRE": "x"}
    assert firecrawl.cles(env) == ["a", "b", "c"]


def test_bascule_sur_la_cle_suivante():
    vues = []

    def appel(chemin, corps, cle):
        vues.append(cle)
        return (402, {"error": "crédits"}) if cle == "a" else (200, {"data": {"web": []}})

    rep = firecrawl.executer("search", {"query": "x"}, env={"FIRECRAWL_API_KEY_1": "a", "FIRECRAWL_API_KEY_2": "b"},
                             appel=appel)
    assert rep == {"data": {"web": []}} and vues == ["a", "b"]
