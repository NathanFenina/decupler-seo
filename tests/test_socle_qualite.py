"""Le socle des 10 réglages : relecture notée jusqu'au seuil, retours réinjectés,
règles tirées des mesures, mesurer avant de conclure, état court, carte des skills,
critère de réussite, et aucune donnée client dans la méthode."""

import csv
import datetime as dt
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from _outils import DossierIsole, lancer, RACINE

SKILL_TEST = "---\nname: projet-test\ndescription: x. Déclencher sur y.\n---\n\n# T\n\nCorps.\n\n## Autre\n\nfin\n"
PRODUCTION = ["seo-brief", "seo-redaction", "seo-copywriting", "seo-optimisation-onpage", "seo-meta-serp",
              "seo-faq-paa", "seo-comparatifs", "seo-lead-magnet", "seo-page-builder-html", "seo-design-pages",
              "seo-programmatique", "seo-humanisation", "seo-schema-jsonld", "seo-local", "geo-linkedin",
              "seo-technique-autofix", "seo-maillage-interne", "seo-reporting", "seo-quick-wins"]


class TestRelecture(DossierIsole):
    def noter(self, *args):
        return lancer("relecture.py", "noter", "--page", "/guide/", *args, cwd=self.dossier)

    def test_boucle_jusqu_au_seuil_puis_remontee(self):
        self.assertEqual(self.noter("--note", "70").returncode, 1)
        self.assertEqual(self.noter("--note", "80").returncode, 1)
        r = self.noter("--note", "84")
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertIn("/guide/", (self.dossier / "rapports" / "a-valider.md").read_text(encoding="utf-8"))
        v = lancer("relecture.py", "verifier", "--page", "/guide", cwd=self.dossier)
        self.assertEqual(v.returncode, 3)

    def test_barème_et_bloquant(self):
        r = self.noter("--axes", "verite=20,structure=15,concret=18,fluidite=14,voix=14,ton=13")
        self.assertEqual(r.returncode, 0, r.stdout)
        with open(self.dossier / "journal" / "relectures.csv", encoding="utf-8") as f:
            self.assertEqual(list(csv.DictReader(f))[-1]["note"], "94")
        # Un nouveau cycle après la sortie publiable ; un bloquant plafonne à 60.
        r = self.noter("--note", "95", "--bloquants", "chiffre absent de faits.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("tour 1/3 · 60/100", r.stdout)

    def test_barème_incomplet_refuse(self):
        self.assertNotEqual(self.noter("--axes", "verite=20").returncode, 0)

    def test_seuil_de_la_config(self):
        self.ecrire("decupler-seo.config.yml", "relecture:\n  seuil: 90\n  tours_max: 3\n")
        self.assertEqual(self.noter("--note", "88").returncode, 1)


class TestRetours(DossierIsole):
    def test_retour_client_reinjecte_dans_le_skill_projet(self):
        self.ecrire(".claude/skills/projet-test/SKILL.md", SKILL_TEST)
        r = lancer("retours.py", "ajouter", "--retour", "plus de « C'est là que »", "--regle",
                   "Pas de transition « C'est là que »", "--skill", "projet-test", "--injecter", cwd=self.dossier)
        self.assertEqual(r.returncode, 0, r.stderr)
        skill = (self.dossier / ".claude/skills/projet-test/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Règles apprises", skill)
        self.assertRegex(skill, r"- \d{4}-\d{2}-\d{2} · Pas de transition")
        self.assertIn("dans projet-test", (self.dossier / "memoire/retours.md").read_text(encoding="utf-8"))
        vide = lancer("retours.py", "a-reinjecter", cwd=self.dossier)
        self.assertIn("Aucun retour en attente", vide.stdout)

    def test_skill_de_methode_jamais_modifie_dans_un_projet(self):
        self.ecrire(".claude/skills/seo-redaction/SKILL.md", SKILL_TEST.replace("projet-test", "seo-redaction"))
        lancer("retours.py", "ajouter", "--retour", "r", "--regle", "Chaque H2 répond en première phrase",
               "--skill", "seo-redaction", "--portee", "tous", "--injecter", cwd=self.dossier)
        self.assertNotIn("Règles apprises",
                         (self.dossier / ".claude/skills/seo-redaction/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("première phrase", (self.dossier / "memoire/a-remonter.md").read_text(encoding="utf-8"))

    def test_un_retour_vu_deux_fois_devient_une_regle(self):
        self.ecrire(".claude/skills/projet-marque/SKILL.md", SKILL_TEST.replace("projet-test", "projet-marque"))
        for page in ("/a/", "/b/"):
            lancer("relecture.py", "noter", "--page", page, "--note", "70",
                   "--corrections", "H2 sans réponse en première phrase", cwd=self.dossier)
        r = lancer("retours.py", "repetes", "--ecrire", cwd=self.dossier)
        self.assertIn("2 fois", r.stdout)
        self.assertIn("première phrase",
                      (self.dossier / ".claude/skills/projet-marque/SKILL.md").read_text(encoding="utf-8"))
        # Deux tours d'une même page : une correction pas faite, pas encore une règle.
        autre = DossierIsole("run"); autre.setUp()
        try:
            for _ in range(2):
                lancer("relecture.py", "noter", "--page", "/a/", "--note", "70",
                       "--corrections", "H2 sans réponse", cwd=autre.dossier)
            self.assertIn("Aucun retour", lancer("retours.py", "repetes", cwd=autre.dossier).stdout)
        finally:
            autre.tearDown()


class TestMesureEtRegles(DossierIsole):
    def test_en_mesure_avant_j28(self):
        lancer("journal.py", "ajouter", "--url", "https://ex.com/p", "--type", "title", "--avant", "a",
               "--apres", "b", "--clics", "40", "--impressions", "3000", "--position", "11", cwd=self.dossier)
        self.assertEqual(lancer("journal.py", "en-mesure", "--url", "https://ex.com/p/", cwd=self.dossier).returncode, 1)
        self.assertEqual(lancer("journal.py", "en-mesure", "--url", "https://ex.com/q", cwd=self.dossier).returncode, 0)

    def test_bilan_ecrit_une_regle_par_skill_et_dans_le_skill_projet(self):
        self.ecrire(".claude/skills/projet-test/SKILL.md", SKILL_TEST)
        self.ecrire("decupler-seo.config.yml", "apprentissage:\n  skill_projet: projet-test\n")
        for i in range(3):
            lancer("journal.py", "ajouter", "--url", f"https://ex.com/{i}", "--type", "title", "--avant", "a",
                   "--apres", "b", "--clics", "50", "--impressions", "4000", "--position", "8", cwd=self.dossier)
            lancer("journal.py", "mesurer", "--id", str(i + 1), "--clics", "30", "--impressions", "3900",
                   "--temoin", "0", cwd=self.dossier)
        for _ in range(2):   # deux bilans : la règle est remplacée, pas empilée
            r = lancer("journal.py", "bilan", "--ecrire", cwd=self.dossier)
            self.assertEqual(r.returncode, 0, r.stderr)
        appr = (self.dossier / "memoire/apprentissages.md").read_text(encoding="utf-8")
        self.assertIn("`seo-meta-serp` · « title »", appr)
        skill = (self.dossier / ".claude/skills/projet-test/SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(skill.count("[mesure-title]"), 1)


class TestEtatCourt(DossierIsole):
    def test_remplace_et_verifie(self):
        for _ in range(3):
            r = lancer("etat_court.py", "ecrire", "--en-cours", "page /a/ à reprendre", cwd=self.dossier)
            self.assertEqual(r.returncode, 0, r.stdout)
        texte = (self.dossier / "memoire/etat.md").read_text(encoding="utf-8")
        self.assertEqual(texte.count("En cours et prochaine étape"), 1)
        self.ecrire("memoire/etat.md", texte + "\n".join(f"- ligne {i}" for i in range(30)))
        self.assertEqual(lancer("etat_court.py", "verifier", cwd=self.dossier).returncode, 1)


class TestStructureDuSocle(unittest.TestCase):
    def test_critere_de_reussite_en_tete(self):
        fichiers = sorted((RACINE / "docs" / "sop").glob("[0-9]*.md")) + [RACINE / "skills" / s / "SKILL.md" for s in PRODUCTION]
        for f in fichiers:
            with self.subTest(fichier=f.name if "sop" in str(f) else f.parent.name):
                t = f.read_text(encoding="utf-8")
                self.assertIn("## Critère de réussite", t)
                bloc = t.split("## Critère de réussite", 1)[1][:1500]
                self.assertIn("Ce qui doit sortir", bloc)
                self.assertIn("C'est fini quand", bloc)
                # En tête : avant toute autre section.
                self.assertEqual(t.index("## Critère de réussite"), t.index("\n## ", t.index("# ")) + 1)

    def test_carte_des_skills_a_jour(self):
        r = subprocess.run([sys.executable, str(RACINE / "scripts" / "carte_skills.py"), "--verifier"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_aucune_donnee_client_dans_la_methode(self):
        """projets.json est la seule exception (CLAUDE.md) : ses noms ne vont nulle part ailleurs."""
        projets = json.loads((RACINE / "projets.json").read_text(encoding="utf-8"))["projets"]
        noms = set()
        for p in projets:
            if "decupler" in p["depot"].lower():
                continue
            noms |= {p["nom"], p["depot"].split("/")[1]}
        trouves = []
        for dossier in ("skills", "agents", "commands", "docs", "templates", "modele-projet", "scripts",
                        "evals", "hooks", "config", "schema", "routines"):
            for f in (RACINE / dossier).rglob("*"):
                if not f.is_file() or f.suffix not in {".md", ".py", ".json", ".yml", ".html", ".txt"}:
                    continue
                t = f.read_text(encoding="utf-8", errors="ignore").lower()
                trouves += [f"{f.relative_to(RACINE)} : {n}" for n in noms if n.lower() in t]
        self.assertEqual(trouves, [], "\n".join(trouves))


if __name__ == "__main__":
    unittest.main()
