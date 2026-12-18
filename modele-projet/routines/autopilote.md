# Autopilote — la routine unique de {{NOM}}

Une session neuve, chaque semaine, qui ne sait rien d'avance : tout ce qu'elle
doit savoir est dans le dépôt. Personne ne lit pendant la routine : elle ne pose
jamais de question et ne reste jamais en attente. Lis `routines/_commun.md`.

## 1. Démarrer
- Branche du jour depuis la branche qui publie (`_commun.md`).
- Lis `memoire/etat.md` (où on en est), `CLAUDE.md`, `memoire/decisions.md`
  (une proposition refusée ne revient pas), `memoire/apprentissages.md`.
- `python3 .claude/decupler-seo/scripts/autopilote.py plan` : la **phase** du site
  (lancement, croissance, maturité), le plan de la semaine et l'autonomie de
  chaque geste. Il écrit `rapports/runs/<date>-hebdo.md` : c'est le journal de run,
  complète-le au fil de l'eau.

## 2. Exécuter le plan, dans l'ordre
Le détail de chaque étape est dans `routines/hebdo.md` (contrôle, chiffres,
indexation, actions validées, notes, contenu, mensuel). Le plan décide **quoi** ;
`hebdo.md` dit **comment**. Ce que le plan marque :
- **auto** : fais-le ;
- **proposer** : une action `a-valider` sur la page de suivi par geste, avec sa
  raison chiffrée (page, impressions, position, gain attendu). Ne l'exécute pas ;
- **valider** : prépare (PR, brouillon relu au seuil), mets l'action en `bloquee`
  « à valider » avec le lien, et passe à la suite.
- **interdit** : ne le fais pas, même si une ancienne consigne le demande.

## 3. Les boucles de retour, chaque semaine
1. **Mesure** : `journal.py mesurer-tout --auto` puis `bilan --ecrire`. Les règles
   « nuit souvent » de `memoire/apprentissages.md` s'appliquent dès cette semaine.
2. **Relecture** : aucune page ne part sous le seuil (`relecture.py`) ; au 3e tour
   elle remonte à l'humain.
3. **Retours humains** : `retours.py a-reinjecter`, `injecter --tout`,
   `repetes --ecrire` : une correction de Nathan devient une règle du skill projet.
4. **Remontée** : ce qui vaut pour tous les sites va dans `memoire/a-remonter.md`
   (une ligne : règle, preuve, date) ; master le reprend le mercredi suivant.

## 4. Clôturer
- `etat_court.py ecrire --en-cours "<ce qui est en cours, la prochaine étape>"`.
- Page de suivi republiée (`_commun.md`), `pilotage.py sauvegarder`.
- `python3 .claude/decupler-seo/scripts/autopilote.py cloture` : corrige chaque
  point signalé avant de pousser.
- Commit, push, PR selon `autonomie.fusion_pr` (`valider` : PR ouverte, action
  « relire et fusionner » ; `auto` : fusion quand les contrôles sont verts).
- Dernier message : 5 lignes au plus. Fait, chiffres de la semaine comparés à la
  précédente, phase, ce qui attend une validation (avec liens), prochaine étape.
