"""Création de projet et synchronisation : c'est ce qui empêche les copies de diverger."""

import json
import subprocess
import sys
import unittest

from _outils import DossierIsole, environnement_propre, lancer


class TestProjet(DossierIsole):
    def creer(self, nom="projet"):
        r = lancer("projet.py", "init", nom, "--nom", "Projet Test", "--domaine", "https://www.exemple.com",
                   "--pays", "SA", "--langues", "ar,en", "--publication", "depot", cwd=self.dossier)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return self.dossier / nom

    def test_creation_complete_et_sans_champ_vide(self):
        p = self.creer()
        for f in ("CLAUDE.md", "decupler-seo.config.yml", "memoire/marque.md", "memoire/faits.md",
                  "journal/modifications.csv", "ROUTINES.md", ".mcp.json", ".gitignore",
                  "routines/_commun.md", "routines/rapport.md",
                  ".claude/skills/projet-marque/SKILL.md", ".claude/skills/seo-cycle/SKILL.md",
                  ".claude/agents/seo-manager.md", ".claude/decupler-seo/scripts/guard.py"):
            self.assertTrue((p / f).exists(), f)
        # .github/ est exclu : la syntaxe des workflows (${{ … }}) n'est pas un champ du gabarit.
        restants = [f for f in p.rglob("*") if f.is_file() and f.suffix in {".md", ".yml"}
                    and ".github" not in f.relative_to(p).parts
                    and "{{" in f.read_text(encoding="utf-8")]
        self.assertEqual(restants, [])
        self.assertIn("mode: depot", (p / "decupler-seo.config.yml").read_text(encoding="utf-8"))

    def test_synchro_automatique_et_sop_embarquees(self):
        p = self.creer()
        workflow = p / ".github/workflows/sync-methode.yml"
        self.assertTrue(workflow.is_file())
        self.assertIn("projet.py", workflow.read_text(encoding="utf-8"))
        sop = sorted((p / ".claude/decupler-seo/docs/sop").glob("[0-9]*.md"))
        self.assertGreaterEqual(len(sop), 14)

    def test_les_skills_pointent_vers_les_scripts_embarques(self):
        p = self.creer()
        texte = (p / ".claude/skills/seo-cycle/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("${CLAUDE_PLUGIN_ROOT}", texte)
        self.assertIn(".claude/decupler-seo/scripts/guard.py", texte)

    def test_nouveau_projet_demarre_en_assisted(self):
        p = self.creer()
        r = lancer("guard.py", "--statut", cwd=p)
        self.assertEqual(json.loads(r.stdout)["mode"], "assisted")

    def test_resynchronisation_idempotente(self):
        p = self.creer()
        r = lancer("projet.py", "sync", ".", cwd=p)
        self.assertIn("0 ajouté(s) · 0 mis à jour", r.stdout)

    def test_workflow_de_synchro_tenu_a_jour(self):
        p = self.creer()
        wf = p / ".github/workflows/sync-methode.yml"
        modele = wf.read_text(encoding="utf-8")
        wf.write_text(modele.replace("issues: write", ""), encoding="utf-8")
        lancer("projet.py", "sync", ".", cwd=p)
        self.assertEqual(wf.read_text(encoding="utf-8"), modele)
        # Réécrit au point de ne plus porter son nom : on n'y touche plus.
        wf.write_text("name: autre chose\n", encoding="utf-8")
        lancer("projet.py", "sync", ".", cwd=p)
        self.assertEqual(wf.read_text(encoding="utf-8"), "name: autre chose\n")

    def test_modification_locale_protegee(self):
        p = self.creer()
        skill = p / ".claude/skills/seo-redaction/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nrègle ajoutée à la main\n", encoding="utf-8")
        r = lancer("projet.py", "sync", ".", cwd=p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("règle ajoutée à la main", skill.read_text(encoding="utf-8"))

    def test_remontee_vers_la_methode(self):
        # Une amélioration faite dans un projet repart vers decupler-seo, jeton de chemin rétabli.
        import shutil
        from _outils import RACINE
        p = self.creer()
        methode = self.dossier / "methode"
        shutil.copytree(RACINE, methode, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests"))
        for commande in (["init", "-q"], ["add", "-A"],
                         ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base"]):
            subprocess.run(["git", "-C", str(methode), *commande], check=True, capture_output=True)
        skill = p / ".claude/skills/seo-audit-contenu/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nAmélioration trouvée sur un client.\n",
                         encoding="utf-8")
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t"}
        r = lancer("projet.py", "remonter", ".", "--vers", str(methode), cwd=p, **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        source = (methode / "skills/seo-audit-contenu/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Amélioration trouvée sur un client.", source)
        self.assertIn("${CLAUDE_PLUGIN_ROOT}", source)
        self.assertNotIn(".claude/decupler-seo/scripts", source)
        branche = subprocess.run(["git", "-C", str(methode), "branch", "--show-current"],
                                 capture_output=True, text=True).stdout.strip()
        self.assertTrue(branche.startswith("remontee/"), branche)

    def test_completer_un_projet_existant(self):
        p = self.creer()
        (p / "Accueil.md").unlink()
        (p / "CLAUDE.md").write_text("mémoire du client", encoding="utf-8")
        r = lancer("projet.py", "completer", ".", cwd=p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        accueil = (p / "Accueil.md").read_text(encoding="utf-8")
        self.assertIn("Projet Test", accueil)
        self.assertNotIn("{{", accueil)
        self.assertEqual((p / "CLAUDE.md").read_text(encoding="utf-8"), "mémoire du client")
        self.assertTrue((p / ".obsidian/app.json").is_file())

    def test_circuit_et_sync_tous(self):
        # Les clones portent le nom du dépôt du registre ; les autres projets sont « non clonés ».
        p = self.creer("decupler-site")
        (p / "memoire").mkdir(exist_ok=True)
        (p / "memoire/a-remonter.md").write_text(
            "| Date | Règle | Origine | Statut |\n|---|---|---|---|\n"
            "| 2026-12-19 | règle utile à tous | relecture | à remonter |\n"
            "| 2026-12-01 | règle déjà remontée | relecture | remontée le 2026-12-05 |\n", encoding="utf-8")
        r = lancer("projet.py", "circuit", "--racine", str(self.dossier), cwd=self.dossier)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("1 règle(s) dans a-remonter.md", r.stdout)
        self.assertIn("non cloné", r.stdout)
        r = lancer("projet.py", "sync-tous", "--racine", str(self.dossier), "--simuler", cwd=self.dossier)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("synchronisé (simulation)", r.stdout)

    def test_rien_a_remonter(self):
        p = self.creer()
        r = lancer("projet.py", "remonter", ".", "--simuler", cwd=p)
        self.assertEqual(r.returncode, 0)
        self.assertIn("rien à remonter", r.stdout)

    def test_deja_a_jour_n_est_pas_une_modification(self):
        # Manifeste en retard (autre branche, fichier ignoré par git) mais fichier déjà à la bonne version.
        p = self.creer()
        manifeste = p / ".claude/decupler-seo/FICHIERS.json"
        donnees = json.loads(manifeste.read_text(encoding="utf-8"))
        donnees["fichiers"][".claude/skills/seo-redaction/SKILL.md"] = "empreinte-perimee"
        manifeste.write_text(json.dumps(donnees), encoding="utf-8")
        r = lancer("projet.py", "sync", ".", cwd=p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_forcer_restaure_la_methode(self):
        p = self.creer()
        skill = p / ".claude/skills/seo-redaction/SKILL.md"
        skill.write_text("écrasé", encoding="utf-8")
        r = lancer("projet.py", "sync", ".", "--forcer", cwd=p)
        self.assertEqual(r.returncode, 0)
        self.assertNotEqual(skill.read_text(encoding="utf-8"), "écrasé")

    def test_skills_du_projet_jamais_touches(self):
        p = self.creer()
        propre = p / ".claude/skills/projet-arabe/SKILL.md"
        propre.parent.mkdir(parents=True)
        propre.write_text("---\nname: projet-arabe\ndescription: x\n---\n", encoding="utf-8")
        lancer("projet.py", "sync", ".", "--forcer", cwd=p)
        self.assertTrue(propre.exists())

    def test_memoire_jamais_touchee_par_la_synchro(self):
        p = self.creer()
        marque = p / "memoire/marque.md"
        marque.write_text("voix du client", encoding="utf-8")
        lancer("projet.py", "sync", ".", "--forcer", cwd=p)
        self.assertEqual(marque.read_text(encoding="utf-8"), "voix du client")

    def test_adoption_d_un_depot_existant(self):
        # Un dépôt qui a déjà son CLAUDE.md et une copie ancienne d'un skill de méthode.
        existant = self.dossier / "existant"
        (existant / ".claude/skills/seo-redaction").mkdir(parents=True)
        (existant / "CLAUDE.md").write_text("# Mémoire existante\n", encoding="utf-8")
        (existant / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        (existant / ".claude/skills/seo-redaction/SKILL.md").write_text("ancienne copie", encoding="utf-8")
        (existant / ".claude/skills/maison/SKILL.md").parent.mkdir(parents=True)
        (existant / ".claude/skills/maison/SKILL.md").write_text("skill maison", encoding="utf-8")

        r = lancer("projet.py", "adopter", ".", "--nom", "Existant", "--domaine", "https://exemple.com",
                   cwd=existant)
        self.assertEqual(r.returncode, 1, "doit s'arrêter : une copie non gérée serait écrasée")
        self.assertIn("seo-redaction", r.stdout)

        r = lancer("projet.py", "adopter", ".", "--nom", "Existant", "--domaine", "https://exemple.com",
                   "--forcer", cwd=existant)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((existant / "CLAUDE.md").read_text(encoding="utf-8"), "# Mémoire existante\n")
        self.assertEqual((existant / ".claude/skills/maison/SKILL.md").read_text(encoding="utf-8"), "skill maison")
        self.assertTrue((existant / "memoire/faits.md").exists())
        self.assertTrue((existant / "CLAUDE.decupler-seo.md").exists())
        # Lancer les scripts embarqués crée des .pyc : ils ne doivent jamais être commités.
        ignore = (existant / ".gitignore").read_text(encoding="utf-8")
        self.assertTrue(ignore.startswith("node_modules/\n"))       # complété, jamais remplacé
        self.assertIn("__pycache__/", ignore)
        self.assertNotEqual((existant / ".claude/skills/seo-redaction/SKILL.md").read_text(encoding="utf-8"),
                            "ancienne copie")

    def test_statut_depuis_la_copie_embarquee(self):
        # Lancé depuis .claude/decupler-seo, le script ne doit pas prendre le
        # dépôt du projet pour une source de la méthode.
        p = self.creer()
        subprocess.run(["git", "init", "-q"], cwd=p, check=True)
        r = subprocess.run([sys.executable, ".claude/decupler-seo/scripts/projet.py", "statut", "."], cwd=p,
                           env=environnement_propre(), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("inconnue", r.stdout)
        self.assertNotIn("disponible ici", r.stdout)


if __name__ == "__main__":
    unittest.main()
