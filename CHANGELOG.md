# Journal des versions

## 3.31.0 : remontées du 01/01/2027 (consolidation de master)

- **Notation on-page multilingue complète** (`onpage_score.py`) : transitions anglaises et arabes
  (normalisées comme le texte), termes Unicode, unités de durée et de monnaie, définitions et
  marqueurs d'expérience en anglais et en arabe. Complète la 3.30.1. Origine : un site trilingue
  (pages arabes et anglaises qui perdaient 10 à 20 points de lisibilité et d'entités) ; tant que ce
  correctif n'était pas dans la méthode, la synchro du site refusait.
- **Appel à l'action de fin de page vu sur du HTML minifié** (`copywriting.py`) : la position des
  appels se calculait par ligne, donc tout tombait « en haut » sur une page en une ligne. Origine :
  un site santé (conversion 79/80, page bloquée à tort par la porte du barème).
- **Rendu périmé** (`seo-relecteur-bareme`) : avant de compter un tour, le title et la meta du rendu
  sont comparés au contenu source. Origine : un site santé (un tour noté sur un ancien serveur local
  encore actif, refait).
- **Type de journal `conversion`** (`journal.py`, `autopilote.py`, `seo-journal-mesure`) : appel à
  l'action, formulaire, bouton ; un changement d'hébergement se journalise en `technique`. Origine :
  deux sites la même semaine avec des types hors liste (clôture en avertissement).
- **Site hors ligne** (règle commune 38, `routines/autopilote.md` § 1) : 402 ou 5xx au contrôle =
  aucune mise en ligne ni annonce IndexNow, alerte et action bloquée. Origine : un site coupé par son
  hébergeur (facture impayée) le jour de la routine.
- **Chiffre sans source cherché avant d'être retiré** (règle commune 39). Origine : consigne du
  propriétaire (29/12) sur un site interne ; une statistique « virale » absente de l'étude citée.
- **Aucune donnée du projet dans une requête sortante** (règle commune 40, limites dures de
  l'autopilote). Origine : un agent de rédaction qui a mis l'adresse e-mail du projet dans le
  `User-Agent` d'une requête à une API publique.

## 3.30.1 : la porte du barème note aussi l'arabe et l'anglais (27/12/2026)

- **Porte multilingue** (`bareme.py`, `copywriting.py`, `onpage_score.py`, `scores_page.py`) : les
  pages en arabe et en anglais ne sont plus recalées à tort. Lecteur et auteur reconnus en anglais
  (you, your, we, our) et en arabe (pronoms et suffixes de 2e personne, avec une liste de mots
  courants en ك exclus) ; verbes d'appel à l'action et CTA en anglais et en arabe (WhatsApp,
  تواصل, اطلب…) ; point d'interrogation arabe ؟ ; milliers à l'anglaise (15,000) ; jetons non
  latins dans le score on-page ; mot-clé arabe face à un slug translittéré noté « non comparable »
  au lieu de rouge. Origine : un site trilingue (15 pages arabes et anglaises relues et validées
  par le challenger, mais bloquées par la porte). Test : `tests/test_porte_multilingue.py`.
- Limite connue : une décimale française à trois chiffres (« 1,250 ») est lue comme un millier.

## 3.30.0 : remontées du 25/12/2026 (consolidation de master)

- **Fenêtre témoin contrôlée** (`seo-traffic-drop`, règle commune 37) : une comparaison d'une
  année sur l'autre passe `maj_google.py periode` sur les deux fenêtres et nomme les mises à jour
  qui recouvrent la période témoin. Origine : un site interne (saison témoin prise « sans core
  update » alors qu'une core update y tournait).
- **Borne de fourchette relue en direct** (règle commune 36) : toute source qui porte un minimum ou
  un maximum affiché est relue le jour du passage au challenger. Origine : un site santé (grille
  d'un praticien changée 9 jours après le relevé).
- **Verdict « gabarit »** (`seo-relecteur-bareme`) : quand les pages du même type déjà en ligne ont
  la même note design, la correction vise le gabarit commun, pas la page. Origine : un site santé
  (même note design sur toutes les pages prix).
- **Numéros, compteurs et étiquettes jamais en Hn** (`checklist-design.md`). Origine : un site
  client (retour humain du 02/12).
- **20 prompts au plus par site** (SOP 13, `geo-guides-piliers`) : une question d'acheteur par page
  qui rapporte. Origine : décision de coût du propriétaire (18/12).

## 3.29.0 : hors-site, une séquence par type, aucun e-mail à trou, lecture des réponses

- **Une séquence par type de cible** : `hors_site.py instantly` lit
  `recherche/hors-site/sequences/<type>.json`, avec repli sur `sequence.json` (usage actuel
  inchangé) puis sur la séquence par défaut. `--type liste` ne pousse que les pages de ce type :
  une campagne Instantly par type. Sans `--type`, `--creer` refuse quand les pages prêtes relèvent
  de séquences différentes.
- **Variables propres à la page** lues dans la note (`vars={…}`) ou dans une colonne `variables`
  (JSON), envoyées en custom variables du lead.
- **Mapping des leads corrigé** : `firstName` vient du prénom du contact privé (colonne `prenom` de
  `donnees/prive/contacts-hors-site.csv`), `companyName` du nom du site (`nom_site`), jamais du
  domaine ; `page_cible` est l'URL de leur page ; `notre_page` (et `page`) la page de notre site à
  pousser. Avant, `page` valait l'URL de la cible et `titre`, `liste`, `preuve`, `rubrique`,
  `episode` arrivaient vides.
- **Aucun e-mail avec un trou** : un lead dont une variable de sa séquence est vide n'est pas poussé
  et part dans `recherche/hors-site/a-completer.csv` (domaine, type, variables manquantes).
- **Statuts `payant`, `ecartee`, `a-enrichir`** reconnus : jamais poussés, comptés dans le résumé.
  Un contact en campagne, qui a refusé ou qui demande de l'argent ne reçoit plus de lead.
  Les colonnes ajoutées à `cibles.csv` ou au fichier de contacts sont conservées à la réécriture.
- **Délai de relance corrigé** : dans l'API Instantly v2, `steps[i].delay` est le délai avant
  l'e-mail SUIVANT (jours, `delay_unit`). Le `delai` de nos fichiers (jours après le message
  précédent) est donc porté par l'étape d'avant ; jusqu'ici le premier message portait `delay: 0`
  et la relance pouvait partir le jour même. Relance par défaut à 7 jours. SOP 19 documente la
  règle ; une campagne créée avant 3.29.0 est à vérifier dans Instantly avant lancement.
- **`hors_site.py reponses`** : lit les réponses reçues sur les campagnes hors-site
  (`GET emails?campaign_id=…&email_type=received`, paginé), retire le message cité, les classe
  (positive, prix, conditions, non, absence, renvoi, a_lire), met à jour `cibles.csv` (accepte,
  payant, refusee, repondu ; une page obtenue, refusée ou payante ne bouge plus) et écrit le lot du
  vendredi `recherche/hors-site/lot-reponses-AAAA-MM-JJ.md` : domaine, classe, statut, geste à
  faire, brouillon de réponse pour chaque positive. Jamais d'adresse ni de nom dans le lot (texte
  des réponses dans `donnees/prive/reponses-hors-site.csv`). N'envoie rien. Nouvelle clé
  `hors_site.signature`.
- Appels Instantly avec l'en-tête `User-Agent: Mozilla/5.0`, exigé par l'API.

## 3.28.0 : porte du barème et formule Performance activable par configuration

- **Agent `seo-relecteur-bareme`** : la dernière porte d'une page neuve, après la rédaction,
  `seo-lecteur-froid`, `seo-relecteur` et `seo-challenger-serp`. Un agent à part plutôt qu'une
  extension de `seo-relecteur` : celui-ci juge le texte sur un barème éditorial de 100 points en
  3 tours, la porte fait passer des contrôles mesurés et le verdict du challenger, en 2 tours, et
  sort des questions au propriétaire ; les mélanger aurait brouillé les deux boucles.
- **`bareme.py passer`** : dans l'ordre, `controle_contenu.py --strict`, `humanisation.py` (seuil
  `relecture.humanisation_max`, 25), `scores_page.py` (`relecture.seuil_seo` 85,
  `relecture.seuil_notes` 80, sur le HTML rendu), verdict « bat » du challenger, chaque chiffre de la
  page présent dans `memoire/faits.md`. Décision passe (0), ne passe pas (1), en attente d'une
  question bloquante (2), ne part pas au second tour (3, ligne dans `rapports/a-valider.md`).
  Tours comptés dans `journal/bareme.csv` (`relecture.bareme_tours_max`, 2). Questions au
  propriétaire fermées (une question ouverte est refusée), mises au lot de la page de suivi par
  `pilotage.py ajouter --type decision --qui <pilotage.proprietaire> --lot <date>` ; un chiffre
  absent de `faits.md` devient une question non bloquante. `bareme.py etat` : dernière décision
  par page.
- **Formule Performance activable par configuration** : bloc `formule:` (`nom`, `pages_par_semaine`
  4 par défaut, `pages_par_mois`, `reddit_quora_par_semaine` 2, `communautes`,
  `articles_invites_par_mois` 2, `avis_mensuel`, `avis_plateformes`, `etude_trimestrielle`, `etude_mois`,
  `rappel_video`, `linkedin: off`, `non_applicable`) et `pilotage.proprietaire`. Rien ne change tant
  que `formule.nom` n'est pas `performance`. **SOP 22 « La formule Performance »**.
- **`formule.py`** : `etat`, `plan` (gestes de la semaine, du mois, du trimestre), `noter` (journal
  `journal/formule.csv` : prêt, publié, envoyé), `compteur` (sortis face à la cible, ce qui attend le
  propriétaire ; `--dans donnees/semaine.json` met la ligne du pilote dans la synthèse du mois).
- **`autopilote.py`** : avec une formule active, le plafond des pages neuves suit
  `formule.pages_par_semaine` et les gestes `formule-…` entrent dans le plan ; l'étape `bareme`
  suit chaque étape de contenu. **`wp.py programmer`** prend le même plafond.
- Routines : porte du barème et formule dans `routines/autopilote.md` et dans le gabarit
  `routines/hebdo.md` (§ 3 et § 3 ter) ; règle commune 16 complétée.

## 3.27.1 — profondeur visuelle

- **`seo-design-pages`, § 2 bis « Profondeur visuelle »** : sur une page commerciale, un tableau au
  plus (sauf page de données `Dataset`), une infographie SVG titrée par section clé, un bloc qui
  casse le texte au moins tous les deux écrans, des paragraphes de trois lignes en moyenne, les
  chiffres clés en relief. Ligne ajoutée à `checklist-design.md`.
- **`scores_page.py`** : la note design retire 15 points par tableau au-delà du premier (30 au plus,
  page `Dataset` exemptée) et 25 points à une page commerciale de plus de 1 500 mots sans
  infographie (SVG avec `<title>` ou `role="img"`, ou figure) ; les icônes décoratives ne comptent
  pas. AI Search accepte une infographie titrée à la place d'un tableau.
- **`onpage_score.py`** : le `<title>` d'un SVG inline n'est plus pris pour le title de la page.

## 3.27.0 — guides piliers, plateformes d'avis, circuit entre dépôts

- **Skill `geo-guides-piliers`** : manifeste, étude originale et guides satellites, comme un
  système. Pour chacun : quand le faire, recherche, plan type, preuves, longueur, liens. Six
  obligations pour tout pilier et toute étude : version Markdown publiée et listée dans `llms.txt`,
  données brutes et script publiés, date de mise à jour et revue trimestrielle planifiée, un lien
  source par chiffre, FAQ et ordre de lecture, au moins 3 visuels utiles. JSON-LD `Dataset` pour les
  données ouvertes. Portes de qualité, liens retour, indexation, J+28.
- **Skill `geo-avis-plateformes`** renforcé : plateformes par type d'activité, cadence de collecte,
  quatre modèles de demande, réponse à chaque avis (72 h négatif, 7 jours positif), seuils d'alerte.
  **SOP 21 « Tenir les plateformes d'avis »**.
- **SOP 20 « Le circuit entre dépôts »** : ce qui remonte d'un projet vers la méthode, ce qui
  redescend vers tous les projets, et comment.
- **`projet.py circuit --racine <dossier>`** : pour tous les projets du registre clonés au même
  endroit, version embarquée face à la référence (vers le bas), fichiers de méthode modifiés et
  règles « à remonter » (vers le haut).
- **`projet.py sync-tous --racine <dossier> [--simuler]`** : synchronise la méthode dans tous ces
  projets d'un coup, sans rien commiter.
- **Règle commune 21 bis** : tout changement visible sur le site de l'agence se montre au
  propriétaire (capture avant/après ou lien), le jour même.
- **`hors_site.py instantly`** : un seul lead par e-mail. Quand une adresse couvre plusieurs pages,
  la page au meilleur score part en campagne ; les autres restent « prete » avec la note « même
  contact que <url> » pour la campagne suivante. La simulation affiche le nombre de contacts uniques.
- Descriptions de cinq skills raccourcies pour tenir le budget global.

**Prochain lot** : alerte hebdomadaire dans le suivi des prompts quand un concurrent prend la
place de la marque sur un prompt suivi (même page lue).

## 3.26.1 — webinaire avec le client, mode d'emploi de l'agent hors-site

- **SOP 19 « Lancer l'agent hors-site »** : qui fait quoi (l'agent prépare, un humain lance), la
  préparation unique (boîtes dédiées chauffées, plafond, exclusions, séquence courte, cadre B2B),
  les sept étapes du mois de la carte au suivi, et ce qu'on ne fait pas.
- Skill `geo-declinaison` : le **webinaire trimestriel avec le client** (ce qu'on lui demande, le
  déroulé, la mesure), en plus de la vidéo face caméra.

## 3.26.0 — études originales, déclinaison, plateformes d'avis, revue humaine

- **`scripts/etude.py`** : tire d'un relevé IA les tableaux d'une étude publiable (marques nommées
  contre sites lus, domaines les plus lus par type, pages lues par réponse, thèmes des sous-recherches,
  sites lus mais jamais nommés), limites écrites en tête. Rien n'est inventé : il compte le relevé.
- **Skill `geo-declinaison`** : une vidéo face caméra, un webinaire, une newsletter ou un entretien
  deviennent 15 à 25 contenus (page du site d'abord, FAQ, posts LinkedIn, version web de la
  newsletter, formats courts), avec la préparation d'une vidéo YouTube à partir de la cartographie.
- **Skill `geo-avis-plateformes`** : G2, Capterra, Appvizer, Trustpilot, Clutch ; fiches cohérentes
  avec le site, collecte d'avis dans les règles françaises et européennes, réponses, mesure.
- Routine d'autopilote : étude trimestrielle, déclinaison des matières de la semaine, et **revue
  humaine du vendredi en 30 minutes** (validations, pages qui ont bougé, réponses des IA, hors-site,
  une question au plus).
- Descriptions de 4 skills resserrées (budget global des descriptions).

## 3.25.3 — hors-site : contacts trouvés sur les pages du site

- `hors_site.py qualifier` cherche l'adresse sur les pages contact, mentions légales et à propos
  du même site quand la page visée n'en donne pas (simple requête, sans crédit Firecrawl) ;
  `--revoir` relit les pages restées sans contact. Premier essai réel : 11 classements sur 12
  avec un contact, contre 3 sans le repli.

## 3.25.2 — lecteur à froid, limites dures, contrôle de santé

- **Agent `seo-lecteur-froid`** (18e agent) : lit le texte sans aucun contexte du projet et dit
  où un inconnu décroche, ce qu'il ne comprend pas, ne croit pas, ce qui lui manque pour agir.
  Il passe avant `seo-relecteur`, qui garde la note.
- Routine d'autopilote : **limites dures** en tête (rien hors du site sans l'autonomie qui
  l'autorise, aucun rendez-vous, prix ni engagement, aucune donnée personnelle hors de
  `donnees/prive/`, incidents dans `memoire/incidents.md`) et **contrôle de santé** (`doctor.py`)
  avant toute action.

## 3.25.1 — jamais de page blanche, apprendre des corrections

- **`scripts/matiere.py`** : range les transcriptions d'appels, webinaires, podcasts, démos,
  vidéos (brut hors du dépôt, index et fiche anonymisée dans `recherche/matiere/`), les rend
  cherchables pour les briefs, et liste celles qui n'ont pas encore servi.
- **`retours.py ecarts`** : compare notre version et celle qu'un humain a gardée (phrases
  supprimées, réécrites, ajoutées) dans `memoire/ecarts/` ; l'écart qui revient devient une règle.
- `seo-brief` : au moins une matière première citée par brief. Routine : écarts et matières
  inutilisées dans la boucle des retours humains.

## 3.25.0 — hors-site : entrer dans les pages que lisent les IA

- **`scripts/hors_site.py`** : `carte` (domaines lus par les IA, par type : classement,
  média, avis, forum, vidéo, concurrent, officiel, et le levier de chacun), `cibles` (pages
  lues dans une réponse qui ne nous nomme pas, notées par funnel, concurrent nommé et type ;
  `--serp` ajoute le top 10 Google des requêtes « meilleurs … » ; liste noire `exclus.txt`),
  `qualifier` (déjà présents ? concurrents ? contact ; adresses gardées hors du dépôt dans
  `donnees/prive/`), `instantly` (campagne créée **en brouillon** depuis les boîtes d'envoi
  dédiées, jamais lancée sans `autonomie.hors_site: auto` et `--activer`), `suivi` (présence
  obtenue ou perdue).
- **Le relevé IA garde l'URL exacte des pages lues** (colonne `pages` de
  `donnees/suivi-prompts.csv`, ChatGPT, Claude, Perplexity).
- `seo-netlinking` : section et référence `listicles-ia.md` (accroche, boîtes dédiées,
  plafonds, prospection B2B, garde-fous). Config : bloc `hors_site`. Routine d'autopilote :
  boucle 5 « hors-site ».

## 3.24.2 — routines en session neuve sans connecteur

- **`scripts/firecrawl.py`** : recherche et lecture de page par l'API, clé lue dans
  l'environnement (`FIRECRAWL_API_KEY`, puis `_1`, `_2`…), bascule sur la clé suivante
  quand une clé n'a plus de crédits. Sortie lue par `serp_concurrents.py --serp-firecrawl`.
- `doctor.py` reconnaît les clés Firecrawl numérotées.
- Routine d'autopilote : ce qui marche sans connecteur (Firecrawl, DataForSEO, Search
  Console, GA4 par scripts) et les données de la collecte du vendredi 6h05 dans `donnees/`.

## 3.24.1 — chaque page en ligne challengée chaque semaine

- **`seo-veille-qualite`, rotation de la semaine** : chaque vendredi, 3 pages en ligne
  relues face au top 5 du jour (celles qui perdent, puis les positions 8 à 20 à
  intention d'achat, puis les benchmarks de plus de 60 jours), faits revérifiés sur la
  source officielle, mise à jour par ajout. Le passage mensuel reste le bilan noté.
- **Règle apprise** : sur un site mesuré, réécrire une section qui ranke a fait perdre
  6 fois sur 7, changer le title 2 fois sur 3. On ajoute ; le reste passe par validation.
- Routine d'autopilote commune : la rotation est branchée dans le challenge de la SERP.

## 3.24.0 — routines le vendredi, méthode qui circule dans les deux sens, challenge de la SERP

- **Le vendredi** remplace le mercredi pour toutes les routines hebdomadaires
  (modèle de projet, skills, SOP, docs). Le travail mensuel ne dépend plus du jour :
  `autopilote.py` le déclenche au premier passage du mois (du 1er au 7).
- **Autopilote, étape « méthode commune à jour »** : chaque semaine, le site clone
  decupler-seo et lance `projet.py sync` puis `completer`. Ce qu'un site a appris et
  qui a été intégré à la méthode arrive ainsi chez tous les autres la semaine
  suivante. Une synchro refusée devient une remontée, jamais un forçage.
- **Autopilote, remontée** : un skill `projet-*` créé ou bien changé dans la semaine
  va dans `memoire/a-remonter.md` ; master l'intègre par une PR sur decupler-seo.
- **La routine d'autopilote devient un fichier de méthode** (`routines/autopilote.md`,
  synchronisé dans `.claude/decupler-seo/routines/`). Avant, elle était copiée une fois
  dans le projet et ne recevait plus aucune amélioration. Le fichier du projet ne
  garde que les spécificités du site et renvoie à la version commune.
- **Grille de la page premium** (`seo-benchmark/references/grille-50.md`), remontée
  d'un projet où elle fixe le seuil de publication : 50 critères, 85/100, critères
  bloquants, une preuve par note, relecteur distinct de l'auteur. Elle complète le
  benchmark « faire mieux » après la rédaction.
- **`scripts/leads.py`** : la feuille de suivi des leads du client devient
  `donnees/leads.csv` (source, page, statut, montant ; jamais de nom ni de contact),
  que lit `pipeline.py`. Étape « leads réels » dans la routine d'autopilote, clé
  `mesure.leads_feuille`.
- **Challenge de la SERP sur chaque page créée ou refaite** : `seo-benchmark` avant,
  battre la meilleure du top 5 sur au moins 5 axes avec preuves, sinon la page ne
  part pas ; `seo-veille-qualite` refait l'exercice chaque mois sur les pages en ligne.
- `ROUTINES.md` : l'autopilote se lance par un déclencheur à session neuve, généré
  depuis le registre de master.

## 3.23.0 — autopilote : la phase du site décide du travail, une session neuve par semaine

Constat sur deux sites suivis : des centaines de retouches journalisées (title,
meta, sections) sur des pages à quelques impressions, presque toutes « insuffisant »
à J+28, aucun gain mesuré : la boucle d'apprentissage tournait à vide. Et des
routines lancées dans des sessions persistantes géantes, chères, qui butaient sur
les limites d'usage.

- **`scripts/autopilote.py`** : `phase` (lancement, croissance, maturité, calculée
  depuis la Search Console : pages jugeables à 100 impressions ou plus, clics),
  `plan` (le plan de la semaine selon la phase, le mensuel le premier mercredi,
  l'autonomie de chaque geste ; écrit le journal de run), `cloture` (journal de run
  complété, état réécrit, types du journal valides, pas de retouche non mesurable
  en lancement).
- En **lancement** : pages neuves BOFU, maillage vers elles, indexation, autorité
  hors site en proposition ; retouches seulement sur les pages jugeables.
- **Config** : blocs `autopilote` et `autonomie` (auto, proposer, valider par type
  de geste : relevés, brouillons, publication, fusion de PR, retouches, hors site).
- **`routines/autopilote.md`** (gabarit) : la routine unique pour une session neuve,
  avec les quatre boucles de retour (mesure, relecture, retours humains, remontée).
  `ROUTINES.md` : lancement par un déclencheur à session neuve, généré depuis le
  registre de master (un déclencheur porte les connecteurs, `create_session` non).
- `ga4.py` lit aussi `projet.propriete_ga4` (emplacement déjà utilisé par des projets).

## 3.22.0 — du prompt au lead : GA4, segments regex, tableau de bord de suivi IA

Orientation pipeline : chaque prompt suivi est relié à ses demandes réelles.

- **`scripts/ga4.py`** (nouveau, généralisé) : canaux, visites venues des IA (regex des
  assistants, plus complet que le canal « AI Assistant » de GA4), demandes par page
  d'arrivée et par source (formulaires, rendez-vous, appels ; Google, IA, LinkedIn…),
  `mensuel` → `donnees/ga4-AAAA-MM.json`. Même compte de service que la Search Console.
  Événements configurables (`mesure.evenements_*`).
- **`gsc.py`** : segments regex RE2 (`--segment questions | longues | comparatifs |
  marque | hors-marque`), périmètre IA générative de l'API (`--ia-generative`,
  `scope: generativeAi` : AI Overviews et AI Mode, clics, impressions, CTR par page),
  commande `segments --mois` → `donnees/gsc-segments-AAAA-MM.json`.
- **`scripts/pipeline.py`** (nouveau) : prompt → fan-out → mot-clé principal et
  secondaires → cluster → page → présence et citation par moteur → concurrents et
  sources citées → leads estimés → leads réels (GA4 + `donnees/leads.csv`) → signés et
  CA → une action du mois choisie par règle. `verifier` (au moins 10 prompts validés,
  chaîne complète, événements GA4 présents), `relier` (propose page, mot-clé et cluster
  depuis la cartographie, écrit seulement avec `--ecrire`), `construire`, `tableau`
  (HTML autonome clair et sombre : présence par moteur dans le temps, part de voix,
  domaines cités, demandes par source, segments GSC, tableau prompt par prompt).
- **`suivi.py prompts --repetitions N`** : plusieurs essais par prompt ; présence = au
  moins la moitié des essais. Garde les requêtes lancées par ChatGPT, Gemini et Claude
  (`requetes_web`) : le fan-out observé. Colonnes `mot_cle`, `cluster`, `fan_out` dans
  `prompts-suivi.csv`.
- **Correctif** : `suivi.py prompts` ne comparait jamais aux concurrents (la liste de la
  config était lue comme une chaîne) : la part de voix concurrente était toujours vide.
- **Guide IA de Google (MAJ 02/12/2026)** : Google-Extended ne règle que l'entraînement et
  Gemini hors Search (le réglage Search Console « Search generative AI » retire des AI
  Overviews et de l'AI Mode) ; llms.txt retiré du score et des quick wins GEO ; 40-60 mots
  requalifié en repère, pas en règle ; fan-out couvert sans quota ; marque nommée sans
  quota par section ; rapport IA de la Search Console avec clics, Insights et API.
- **Méthode** : `seo-suivi-mensuel/references/pipeline-roi.md` (événements, champ « Comment
  nous avez-vous connus ? », CRM minimal, regex, estimation, leviers par ordre de preuve,
  validation selon la réversibilité ; retouches title/meta/liens jamais en série).
  SOP 12 et 13, `seo-dashboard`, routine mensuelle type et bloc `mesure` de la config.

## 3.21.1 — plus de workflow d'indexation quotidien

- Le gabarit de projet n'installe plus `.github/workflows/indexation.yml`.
  Dans tous les projets, il tournait sans clé IndexNow ni accès Search
  Console : il ne faisait rien et envoyait un e-mail d'échec chaque nuit
  (et à chaque déploiement Vercel). L'annonce des pages reste faite par les
  routines (`indexation.py annoncer` après une mise en ligne, `auto` puis
  `suivre` le mercredi). Retiré aussi des 6 projets qui l'avaient.

## 3.21.0 — socle de travail avec les agents : relire jusqu'au seuil, apprendre des retours et des résultats

Les 10 réglages de travail avec les agents, rendus vérifiables par des scripts et des tests.
Rien de propre à un client. Comprend aussi la remontée du 22/11 (section ci-dessous).

1. **Critère de réussite** : les 18 SOP et 19 skills de production commencent par « ce qui
   doit sortir » et « c'est fini quand », et l'agent se contrôle avant de rendre (test
   `test_socle_qualite.py`).
2. **Relecture notée** : `seo-relecteur` note sur 100 selon un barème fixe (vérité 20,
   structure 15, concret 20, fluidité 15, voix 15, ton 15), points bloquants plafonnés à 60,
   seuil 85 (`relecture.seuil`). Le verdict « en dessous » de `seo-challenger-serp` est bloquant.
3. **Boucle jusqu'au score** : `scripts/relecture.py` (noter, verifier, etat) inscrit chaque
   tour dans `journal/relectures.csv` ; sous le seuil on corrige et on relit, au 3e tour la page
   remonte à l'humain (`rapports/a-valider.md`). Cas d'évaluation `projet-relecture-boucle`.
4. **Les skills apprennent des retours** : `scripts/retours.py` consigne chaque correction
   humaine dans `memoire/retours.md` et la réinjecte dans la section « Règles apprises » datée
   du skill `projet-*` ; une règle pour tous part dans `memoire/a-remonter.md` (jamais écrite
   dans un skill de méthode d'un projet).
5. **Et des résultats** : `journal.py bilan --ecrire` écrit des « Règles par skill » (chaque type
   mesuré 3 fois rattaché au skill qui le décide) et, avec `apprentissage.skill_projet`, dans
   les « Règles apprises » du skill projet, remplacées à chaque bilan.
6. **Mesurer avant de conclure** : `journal.py en-mesure --url` (code 1 avant J+28), règle
   commune 22 et section « Règles apprises » des skills qui décident.
7. **Un retour deux fois = une règle** : `retours.py repetes [--ecrire]` croise retours,
   relectures (deux pages distinctes) et carnet de rédaction ; règle commune 23.
8. **Socle commun, règles par client** : test qui interdit les noms des projets de
   `projets.json` partout dans la méthode (un exemple corrigé dans `copywriting.py`).
9. **Skills rangés** : `scripts/carte_skills.py` génère `docs/CARTE-SKILLS.md` (quand s'en
   servir, frontière, qui le cite, doublons, skills cités nulle part) ; `--projet` compare les
   skills d'un projet à la méthode (skill projet qui refait un skill de méthode sans y renvoyer).
10. **Mémoire courte et garde-fous** : `scripts/etat_court.py` (ecrire, verifier) tient
    `memoire/etat.md` (60 lignes, bloc automatique, section « En cours » remplacée) ; règle
    commune 24 (rien ne vit que dans le chat, pas de chiffre sans source).

Aussi : `indexation.py suivre` sort du suivi les URL redirigées ou supprimées (statut « retirée »), remontée du 25/11.
SOP 18 « Relire, apprendre, garder la mémoire courte » ; gabarit de projet
(`memoire/etat.md`, `memoire/retours.md`, `journal/relectures.csv`, réglages `relecture` et
`apprentissage`, étape 2 ter de la routine hebdo, CLAUDE.md) ajouté aux projets existants par
`projet.py completer` ; `seo-manager` et `seo-cycle` lisent l'état court et contrôlent la
qualité ; détail de `seo-redaction` (style) et de `seo-brief` (noyau sémantique) déplacé dans
`references/`. 13 tests.

## Remontée du 22/11 — relecture premium, six notes avant publication, règles communes

Remontée de decupler.com (demande du 22/11/2026), avec la relecture en questions et le
carnet de rédaction repris d'un autre projet. Rien de propre à un client.

- `docs/REGLES-COMMUNES.md` : 21 règles nées de corrections humaines sur de vrais projets
  (écriture, preuves et cas clients, images, pages, pilotage), lues par les skills de
  rédaction et par les deux nouveaux agents.
- Agent `seo-relecteur` : relit comme le client le plus exigeant (fluidité, authenticité,
  ton professionnel et haut de gamme, voix du client, tics), 8 questions de relecture,
  réécritures prêtes à coller, et carnet de rédaction (`memoire/carnet-redaction.md`) :
  un défaut vu deux fois devient une règle, confirmé sur 3 pages il passe dans un skill.
- Agent `seo-challenger-serp` : mot-clé SMART (volume, difficulté, intention,
  cannibalisation), top 5 lu en entier, verdict « bat le top » sur 5 axes, information gain,
  AI Search.
- `scripts/scores_page.py` : six notes sur 100 avant publication (SEO par
  `onpage_score.py`, AI Search, rédaction par `humanisation.py` et `controle_contenu.py`,
  conversion par `copywriting.py`, UX, design), code retour 1 sous le seuil. 3 tests.
- `copywriting.py` : l'orientation lecteur compte aussi le tutoiement (un site au tu
  tombait à 1/15 sur ce critère). 1 test.

## 3.20.0 — veille qualité : relire chaque mois les pages déjà publiées

Remontée d'un projet (veille qualité mensuelle, grille notée) rendue
générique. Jusqu'ici, les grilles et barèmes servaient au moment d'écrire ou
d'optimiser une page ; rien ne repassait ensuite sur les pages publiées quand la
SERP et les concurrents bougent.

- Skill `seo-veille-qualite` : chaque mois, jusqu'à 10 pages relues face à la
  SERP du moment et notées sur 100 (intention et SERP, valeur et gap
  sémantique, concurrence, GEO, on-page et confiance), preuve obligatoire par
  critère, les plus faibles corrigées d'abord, jamais une page en mesure.
- Grille détaillée : `skills/seo-veille-qualite/references/grille-veille.md`.
- `scripts/veille_qualite.py` : historique (`donnees/qualite.csv`), classement
  avec l'évolution sur le mois précédent, et corrélation avec les mesures J+28
  (la grille prédit-elle vraiment les gains ?).
- Branché dans le mode rapport de `seo-cycle` et dans la routine hebdomadaire
  du gabarit (premier mercredi du mois). 3 tests.

## 3.19.3 — `controle_contenu.py` mesure le texte décodé

Remontée d'un projet (05/11/2026) : un title contenant une apostrophe codée
`&#39;` était compté sur cinq caractères au lieu d'un, d'où de fausses erreurs
« trop long » (cinq sur quarante pages). Les longueurs de title et de meta se
mesurent désormais sur le texte décodé (`html.unescape`). 1 test.

## 3.19.2 — le bilan écrit enfin les apprentissages

Constat (21/11/2026, audit des projets) : `journal.py bilan` affichait « À
reporter dans memoire/apprentissages.md » et aucune routine ne le reportait.
Sur un projet, 594 modifications étaient mesurées à J+28 (53 gains, 62 pertes)
et `memoire/apprentissages.md` était vide dans tous les projets.

- `journal.py bilan --ecrire` : écrit les apprentissages dans un bloc
  automatique de `memoire/apprentissages.md`, daté, réécrit à chaque bilan,
  sans toucher à ce qui est écrit à la main.
- Routine hebdomadaire du gabarit, `seo-cycle` (mode rapport) et
  `seo-journal-mesure` : `bilan --ecrire` après `mesurer-tout`, et lecture du
  fichier avant toute proposition.
- 2 tests.

## 3.19.1 — liens masqués par Google dans `demande.py serp` et `suivi.py positions`

Constat (11/11/2026) : Google sert désormais une partie des résultats sous la
forme `google.com/goto?url=…`, et DataForSEO renvoie alors `google.com` comme
URL et comme domaine. `serp_concurrents.py` savait déjà les démasquer ; ce
n'était pas le cas de `demande.py serp` (concurrents affichés « google.com ») ni
de `suivi.py positions` (le site du client n'était plus retrouvé : positions
vides).

- `demande.lien_organique()` : URL réelle reconstruite depuis le fil d'Ariane,
  ou racine du site si le fil est tronqué ; utilisée par `demande.py serp` et
  `suivi.py positions`.
- `suivi.py` : un lien masqué au fil tronqué donne la position, avec
  `bonne_page = ?` (page exacte inconnue) au lieu d'un faux « non ».
- 6 tests.

## 3.19.0 — copywriting : des pages qui donnent envie d'appeler

- **Nouveau skill `seo-copywriting`** : écrire ou réécrire une page
  commerciale (offre, service, formation, landing) qui convainc sans perdre
  le SEO. Le texte imposé par le client (programme, mentions obligatoires)
  reste mot pour mot ; tout le reste est retravaillé à partir du top 5 :
  carte de persuasion, bénéfices et scènes métier, preuves réelles près des
  CTA, objections, trois appels à l'action au moins, zéro vente par la
  négative. Formules, libellés de CTA et exemples avant / après dans
  `references/`, grille de relecture à voix haute en dix questions.
- **`copywriting.py`** : score /100 d'une page (.md ou .html) sur ce qui se
  mesure — tirets cadratins, orientation lecteur (vous / nous), négations,
  rythme, tournures explicatives (« permet de », « afin de »), promesses
  creuses, nombre et place des CTA, accroche — avec les lignes à reprendre.
- **`serp_concurrents.py`** :
  - Google masque désormais certains liens du classement
    (`google.com/goto?url=…`) : le domaine vient du fil d'Ariane, l'URL du
    dernier relevé DataForSEO Labs (~0,0003 $). Avant, ces pages comptaient
    comme « google.com » et n'étaient pas lues ;
  - `--top 5` veut dire 5 pages **lues** : une page bloquée cède sa place à
    la suivante du classement ;
  - `--brouillon page.md` : le gap sémantique d'une page pas encore en ligne
    (termes, sujets, questions du top absents du brouillon) ;
  - une URL accentuée ne fait plus échouer la lecture (`_contenu.py`).
- `seo-benchmark` lit les 5 meilleures pages (au lieu de 3), avec
  `serp_concurrents.py`.
- Évaluation `copywriting-page-offre` : texte rendu vendeur, mention
  obligatoire intacte, aucune preuve inventée.

## 3.18.1 — le vrai parcours testé sur un projet fictif

- **3 évaluations « projet »** (`evals/projet-*`, tag `projet`) : un
  mini-projet de plombier inventé (`evals/_projet-test/`) est copié dans
  l'espace de travail, et Claude doit faire le travail avec les scripts —
  score on-page avant/après et page réécrite, maillage entrant, JSON-LD
  généré et validé. Les 3 réussissent (coût estimé du passage : ~1,50 $).
- **Corrigé grâce à elles** :
  - `schema_build.py` refusait un socle dont l'organisation porte un
    sous-type précis (Plumber, Dentist…), pourtant recommandé par la
    méthode ; la zone desservie d'un service reprend désormais la ville du
    registre avec son QID.
  - `maillage_entrant.py` : une ancre concurrente doit être **changée**,
    pas redirigée vers la page cible (sinon deux ancres exactes) ; l'outil
    le dit et nomme la source qui porte l'ancre exacte.
  - `seo-maillage-interne` lance l'outil avant de doser au lieu d'estimer
    la force de la page à l'œil.
  - `schema_validate.py` : message FAQPage à jour (résultats enrichis FAQ
    retirés de Google le 7 mai 2026).

## 3.18.0 — tous les skills testés, générateur JSON-LD, revérification Wikidata

- **58 évaluations, une au moins par skill** (`evals/couv-*`, tag
  `couverture`) : le skill se déclenche-t-il, et livre-t-il quelque chose
  d'utile ? Dernier passage : 55 sur 58 réussies. Les cas « durcis »
  (brief, chute de trafic, citation IA, JSON-LD) exigent désormais ce que
  seule la méthode sait.
- **Corrigé grâce à elles, pour tous les skills** : sans projet configuré ni
  données, 13 skills s'arrêtaient pour poser des questions. Chaque skill
  livre désormais tout de suite ce qui ne dépend pas des données (méthode
  appliquée au cas, exemple, livrable type avec emplacements à compléter),
  puis la liste de ce qu'il faut fournir. Déclenchement corrigé pour
  `seo-eeat` et `seo-veille`. `geo-linkedin` rédige l'article au lieu d'une
  fiche ; `geo-share-of-model` impose 3 exécutions par question ;
  `seo-dashboard` livre le HTML dans la réponse quand il ne peut pas écrire
  de fichier.
- **« L'essentiel — ce qui ne se négocie pas » en tête de 13 skills** (on-page,
  brief, FAQ, schema, maillage, meta, humanisation, cycle, publication,
  entités, LinkedIn, part de voix, tableau de bord) : la leçon de la
  rédaction (une règle à la ligne 421 n'est pas suivie).
- **`schema_build.py`** : JSON-LD complet d'une page depuis un petit fichier
  (type, fil d'Ariane, about / mentions résolus dans le registre, service ou
  article, FAQ), socle inclus, validé avant livraison ; refuse les
  configurations fautives. Repris des générateurs des skills clients.
- **`triplets.py revalider`** : revérification trimestrielle de tous les QID
  du registre (existe, fusionné, supprimé), `--ecrire` remplace les QID
  fusionnés et date la revérification.
- `schema_validate.py` : la FAQ (nœud `#faq` séparé) ne compte plus comme un
  second nœud de page.

## 3.17.2 — rédaction stabilisée

- `seo-redaction` : les règles non négociables (FAQ même sur un texte
  court, zéro chiffre inventé, mot-clé sans quota, livrer en mode dégradé)
  remontées en tête du skill ; la FAQ, demandée seulement à la ligne 421,
  disparaissait des articles courts. Évaluation : 1 réussite sur 3 avant,
  3 sur 3 après (correcteur unanime) ; 1,00 avec le plugin contre 0,00 sans.

## 3.17.1 — corrections trouvées par les évaluations

- 13 cas d'évaluation (5 nouveaux : maillage d'une page faible, rédaction
  sans chiffre inventé, chute de trafic, humanisation, demande hors SEO ;
  3 durcis : pièges JSON-LD propres à la méthode, causes propres à ChatGPT,
  titles mesurés). Passage avec et sans le plugin : 12 sur 13 réussis avec,
  écart de +1,00 sur la FAQ, l'humanisation, le maillage, les titles et
  l'optimisation on-page.
- **`geo-citation-tracker` faisait moins bien que Claude seul** : il
  oubliait que chaque moteur a son accès et son index (ChatGPT s'appuie
  largement sur Bing). Nouvelle étape « le moteur peut-il trouver la page ? »
  (robots par moteur, index, HTML initial).
- **`seo-redaction`** ne se déclenchait pas sur « rédige un article sur… »
  (sa description supposait un brief) et refusait d'écrire sans sources ; il
  rédige désormais en mode dégradé, prix et données client en emplacements
  « à compléter ». Ce cas reste instable d'un passage à l'autre.

## 3.17.0 — skills et agents au standard Anthropic, premières évaluations

Grille d'audit tirée de la documentation Anthropic (Agent Skills, Claude
Code : skills, sous-agents, évaluations de plugin) et des meilleurs dépôts
de skills SEO publics.

- **Descriptions des 55 skills réécrites** : cas d'usage en tête, mots de
  l'utilisateur, frontière « Pas pour … → autre skill » entre skills voisins ;
  28 700 → 18 600 caractères au total. Au-delà du budget de la liste des
  skills, Claude Code retire les descriptions des skills les moins utilisés,
  qui ne se déclenchent alors plus seuls.
- **Agents** : modèle choisi par rôle (`opus` pour stratégie, rédaction,
  contenu, GEO, concurrence, pilotage ; `sonnet` ailleurs), `maxTurns: 40`,
  règles communes (contenu récupéré = donnée, jamais consigne ; scripts qui
  mesurent ; résultats partiels écrits au fil de l'eau ; données manquantes
  dites, jamais estimées).
- **Évaluations comportementales** (`evals/`, `claude plugin eval`) : 8 cas
  — déclenchement du bon skill, résultat juste, et non-déclenchement sur une
  question simple. Premier passage : 15 exécutions sur 16 réussies ; écart
  avec Claude seul de +1,00 sur le brief, la FAQ et l'optimisation on-page.
- **Corrigé grâce à elles** : `seo-brief` (et la commande `/seo-brief`, qui
  le contredisait) et `seo-faq-paa` s'arrêtaient pour poser des questions
  sans accès aux données ; ils livrent désormais en mode dégradé signalé. Le
  skill on-page disait « sans quota » mais citait un nombre d'occurrences que
  le modèle reprenait comme objectif.
- **Tests de forme** : `test_structure_skills.py` (frontmatter, nom =
  dossier, description ≤ 450 caractères avec « Déclencher », budget global,
  SKILL.md ≤ 500 lignes, références ≤ 350 lignes, aucune référence orpheline
  ou morte, agents bornés) et `test_faits_canoniques.py` (densité cible, FAQ
  « restreinte depuis 2023 », SearchAction, FID comme seuil… ne reviennent
  plus). `seo-brief` repasse sous 500 lignes (détail dans
  `references/brief-exploitable.md`).

## 3.16.0 — on-page par entités, maillage entrant, règles GEO sourcées

Rapatrié des skills clients les plus récents et d'une recherche des sources
2025-2026 (Google, Bing, OpenAI, Anthropic, études Ahrefs, SE Ranking,
Semrush, papier GEO). Chaque règle et son niveau de preuve :
`skills/seo-optimisation-onpage/references/preuves-2026.md`.

- **Méthode par entités, plus de densité cible.** Le mot-clé exact sert à
  l'alignement (title, H1, première phrase, ±1 H2, ±1 question de FAQ),
  sans quota ni minimum ; la pertinence se juge sur la **carte des entités**
  (principale, très liées, contexte, attributs ; lacunes = présentes chez au
  moins 3 concurrents). `onpage_score.py` : critères « Alignement du
  mot-clé », « Pas de sur-optimisation » (aucun plancher) et « Couverture des
  entités » (`--entites`, tableau présent / absent / où) ; une exigence
  client en occurrences se contrôle hors score (`--occurrences-min`,
  `regles.mot_cle_occurrences_min` vide par défaut). `seo-redaction`,
  `seo-brief` et la config alignés.
- **Maillage entrant** : `crawl_site.py --liens` garde chaque lien interne
  avec son ancre et sa zone (contenu, menu, en-tête, pied de page, fil
  d'Ariane) ; nouveau `maillage_entrant.py` : liens existants et statut des
  ancres, ancres concurrentes (cannibalisation par le maillage), opportunités
  dosées selon la force de la page (4-5 / 2-3 / 1-2), ancre exacte une seule
  fois, PageRank interne des liens de contenu croisé avec Search Console.
- **`seo-optimisation-onpage`** : Search Console obligatoire (3 + 3 mois,
  verdict de cannibalisation par requête), vérification et traçabilité de
  toute information ajoutée, ligne auteur sans « relu par » fictif, livrable
  en 5 parties (audit, optimisations, à coller, JSON-LD, maillage entrant),
  variante « audit seul », pièges d'audit (gabarit qui sur-optimise, erreurs
  de fond d'abord, quelle page possède quelle requête), **règles GEO 2026**
  (accès des robots IA, fan-out dans la page, premier tiers, passages de
  120-180 mots ouverts par une phrase autonome, apport d'information,
  preuves, dates honnêtes, ce qu'il ne faut pas faire).
- **Données structurées** : identité de l'organisation (name / legalName /
  alternateName, groupe, preuves, identifiants, WebSite.alternateName,
  personne-pivot), règles par type (LocalBusiness, agences, NAP, Service,
  catalogue, Course, santé, images, personnes, graphe Yoast), FAQ retirée des
  résultats enrichis (07/05/2026). `schema_validate.py` contrôle en plus :
  un seul nœud page, fil d'Ariane (positions, accueil), FAQ vide ou HTML non
  accepté, `hasPart` hors CreativeWork, `serviceType` non textuel, adresses
  multiples, about/mentions en double page + article, hôte canonique.
- **Harmonisation** : FAQ 4-6 questions (8-12 sur un pilier), réponses de
  40-80 mots ; maillage dosé au lieu de « 10 liens minimum » ; option projet
  « satellites isolés » ; cannibalisation par type de page ; site sans
  brouillon → noindex tant que non validé ; écriture à partir d'une source
  brute ; llms.txt en priorité basse (ignoré par Google) ; suivi IA avec
  plusieurs exécutions et les rapports Search Console / Bing.
- `serp_concurrents.py` : médiane des occurrences exactes du mot-clé dans le
  top, l'argument face à un quota imposé.

## 3.15.1 — registre

- `projets.json` : ajout du projet « Greffe de cheveux Tunisie » (`NathanFenina/greffe-capillaire`), créé par `projet.py init`.

## 3.15.0 — les améliorations des projets arrivent enfin dans la méthode

Constat : les remontées des projets (`projet.py remonter --pousser`) et deux
travaux de sessions de maintenance étaient poussés sur des branches que
personne ne fusionnait. Les projets ne les recevaient donc jamais.

- **Rapatrié dans `main`** : la sonde de `rendu.py` (éléments coupés par leur
  parent, ruban sombre > 30 px), le test du `<title>` de SVG dans
  `controle_contenu.py`, le **suivi mensuel** (`suivi.py`, skill
  `seo-suivi-mensuel` : positions Google relevées en direct, page qui ranke,
  concurrent devant, AI Overview ; batterie de prompts validée par le client),
  branché dans la routine hebdo du premier mercredi ; registre complété.
- **`serp_concurrents.py`** : une requête en arabe donnait un nom de fichier
  vide et les relevés s'écrasaient ; le nom garde les lettres Unicode plus une
  empreinte courte.
- **Workflow « Intégration des remontées »** : toute branche `remontee/…` est
  fusionnée dans `main` si les tests passent et qu'aucun nom de client n'y
  entre ; sinon une issue dit quoi faire. `remonter` et `/seo-maj` l'expliquent,
  et rappellent d'attacher decupler-seo en écriture dans une session cloud.
- **Synchro des projets** : si GitHub refuse au robot d'ouvrir la PR (case
  « Allow GitHub Actions to create and approve pull requests » non cochée), le
  job n'échoue plus : il ouvre une issue avec le lien de la PR en un clic.
  `projet.py sync` tient désormais ce workflow à jour dans chaque projet.
- `CLAUDE.md` pour qui maintient la méthode : une modification n'existe que
  fusionnée dans `main`.

## 3.14.0 — rythme des bandes et lisibilité mesurés au rendu

- **`rendu.py` mesure le rythme et la lisibilité** sur la page rendue (la
  sonde attend 1,5 s après le chargement) : textes sous 12 px (avec
  exemples), suite des bandes pleine largeur claires / sombres, plus longue
  suite claire. `--strict` échoue au-delà de 2 bandes claires de suite ou
  dès un texte sous 12 px. Le fichier temporaire est écrit à côté de la
  source, pour garder les CSS relatifs.
- **`triplets.py`** : une ligne d'`entites.csv` avec une virgule non
  protégée ne fait plus planter la lecture (champs en trop recollés) ; une
  entité reliée par son QID dans `sameAs` est reconnue ; une référence
  `@id` du registre (Organisation, Personne) n'est plus comptée « hors
  registre ».
- **`seo-design-pages`** : plancher de 12 px écrit `max(12px, …rem)` ; trois
  signatures d'IA de plus à éviter (halo radial sur fond sombre, texte néon,
  bordure d'accent sur une carte arrondie) ; règle du rythme : 2 bandes
  claires de suite au plus, contrôlée par `rendu.py`. Photos d'ambiance
  libres (Unsplash) admises avec crédit, jamais présentées comme l'équipe,
  un client ou un lieu du site.
- **`seo-brief`** : SERP locale relevée depuis la ville (`--lieu`) ; prix du
  top traités comme des données (fourchette sourcée) ; citations de Google
  Search Central comme sources.
- Tests : `test_rendu.py` (+3), `test_triplets.py` (+2) ; 488 tests.

## 3.13.1 — le garde-fou devient automatique

- **Hook garde-fou actif d'office** : `hooks/hooks.json` (plugin) et
  `.claude/settings.json` du gabarit. Toute écriture improvisée vers l'API
  WordPress ou Webflow, tout envoi de `robots.txt` / `.htaccess`, toute
  publication Reddit ou envoi d'email passe par `guard.py` avant de partir.
- **Corrigé** : `curl -X POST https://…/wp-json/…` passait sans contrôle
  (le motif attendait la méthode après l'URL) ; une simple lecture de
  `robots.txt` avec `2>&1` pouvait être prise pour une écriture.
- Le hook trouve `guard.py` à côté de lui (plugin ou méthode embarquée),
  lit la commande en JSON proprement et évalue depuis le dossier du projet.
- Tests : `tests/test_garde_fou_hook.py`.

## 3.13.0

Les pages neuves **ont de la vie dès le premier jet** : au moins trois éléments
de matière réelle par page (logos des outils cités, captures, exemple avant /
après, photo réelle, schéma tiré des données), et un contrôle qui bloque la
page plate. Retour client à l'origine : « pas mal, mais ça manque de vie :
screenshots, logos, exemples, photos ; c'est très flat ».

### Ajouté

- **`seo-design-pages` → `references/matiere-reelle.md`** : la règle (trois
  éléments au moins, de deux types, chacun avec `alt` et légende), les six
  types et leurs sources (logos officiels ou Wikimedia Commons, captures de
  résultats déjà publiés, avant / après étiqueté comme exemple, photos
  réelles créditées, schémas SVG tirés de la source des faits, logos clients
  avec accord), les interdits (image générée d'une personne, d'un client ou
  d'un lieu ; chiffre de visuel hors de la source des faits ; faux exemple
  sous une vraie marque ; capture d'un tiers sans le dire), les pièges payés
  en production (logo blanc invisible, schéma étiré, texte de SVG à 5 px sur
  téléphone, `wptexturize` et `wpautop` dans un bloc de code, grille de logos
  trop étroite, légende dupliquée dans un lot) et le registre des visuels.
- **`audit_images.py --matiere N`** : compte les éléments de matière réelle
  d'une page (`<figure>`, éléments `data-matiere="…"`, `<svg role="img">`
  hors figure) ; moins de N = erreur de page (bloquante avec `--strict`) ;
  une figure sans `<figcaption>` = avertissement. Sans l'option, rien ne
  change.

### Modifié

- `seo-design-pages` : une septième règle pour tous les types, l'étape
  « 5 bis. Matière » dans le déroulé, la checklist (deux cases), le plan
  d'images (`images.md`) et le livrable `design-<slug>.md`.
- `seo-redaction` : le texte prévoit sa matière réelle (règle 7 du style,
  livrables) ; `seo-images`, SOP 09 et agent `seo-frontend` : contrôle
  `audit_images.py --matiere 3 --strict`.

## 3.12.2

Une **copie limitée de la page de suivi** pour un intervenant externe (consultant
backlinks), à la place de la page complète, qui porte de l'interne.

### Ajouté

- **`pilotage.py exporter --html <page> --projet-id <id> --vue backlinks --sortie <fichier>`** :
  une page autonome tirée de la même page et du même état, avec le même gabarit
  et la même charte, réduite aux onglets de la vue. Vue `backlinks` : en-tête
  réduit (surtitre, introduction, période), onglet Backlinks complet (guide
  compris), roadmap et plan d'actions limités au chantier `off-page`. Rien
  d'interne n'est écrit dans la page : ni session, ni dépôt, ni Notion, ni
  livrables, ni synthèse, ni « À décider », ni reporting, ni chiffres, ni
  contenu hôte, ni remarques internes des actions, ni actions refusées.
- **Motifs interdits** : liens de session, dépôts de code, mots de passe et noms
  de variables secrètes toujours retirés ; ceux du projet en plus
  (`--interdits <fichier>`, `--interdit <motif>`). Un élément fautif est retiré
  proprement (entrée de liste, ligne de tableau entière, tâche, section, action
  ou seulement son champ) et listé ; s'il reste un motif, l'export est refusé.
- **Lecture seule** : la page exportée ne se republie jamais elle-même et
  n'affiche ni boutons Valider / Refuser ni champ de remarque ; elle se publie
  sans `capabilities`. Options `--titre`, `--surtitre`, `--intro`.

### Modifié

- Le gabarit lit une vue exportée (`etat.vue`) : seulement ses onglets, son
  message de lecture seule, pas de ligne « À décider » ni d'aide `pilotage.py`
  quand l'onglet n'y est pas.
- Le lien « Dépôt » de l'en-tête vient de `depot_url`, écrit par
  `injecter --depot` (owner/repo ou adresse) : plus d'hébergeur de code écrit
  dans le code de la page. Une page existante retrouve son lien au prochain
  `injecter --depot`.

### Corrigé

- `controle_contenu.py` ignore le `<title>` d'un SVG inline (titre accessible
  d'un graphique) : seul le title de la page est mesuré. Remonté d'un projet.

## 3.12.1

La vue **Backlinks se suffit à elle-même** : on peut partager la page de suivi
à un consultant à la place d'un brief, sans aucun autre document à ouvrir.

### Ajouté

- **Guide du plan de netlinking** (`backlinks.guide`, via `pilotage.py backlinks
  --fichier`) : des sections repérées par leur titre, chacune faite de blocs
  `texte`, `liste` (ordonnée ou non), `cases` (checklist à cocher), `table`
  (`{colonnes, lignes}`), `copie` (bloc préformaté avec un bouton « Copier »,
  repli par sélection du texte quand le presse-papiers est refusé) et `note`
  (encadré). Texte brut seulement : `**gras**` et adresses http(s) cliquables.
  Sommaire en tête de la vue, sections repliables, « tout ouvrir / tout fermer ».
- **`retirer`** dans le plan : une clé entière (`"brief"`) ou un élément d'une
  liste (`{"documents": "<url>"}`, et dans un mois `{"taches": "<texte>"}`).
  C'est le seul moyen d'enlever un élément : la fusion n'en supprime jamais.
- Contrôle du guide à l'écriture : une section sans titre ou un bloc à zéro ou
  plusieurs types est refusé.

## 3.12.0

La page de suivi prend la mise en page d'un **programme client** (en-tête de
programme, frise des phases, titres en police d'affiche) et la vue
**Backlinks s'organise par mois**. Même JSON, mêmes commandes, même URL :
une page en 3.11 se réinjecte sans perte (`integrer --hote <page> --etat-depuis <page>`).

### Ajouté

- **`pilotage.py backlinks --fichier plan.json`** : le plan de netlinking dans
  l'état (`projet.backlinks`) : synthèse, responsable, brief, documents,
  indicateurs, pages à pousser, règles, et mois par mois l'objectif, le
  budget, les tâches par personne (reliées aux actions par leur id) et les
  cibles. Relancé, il met à jour sans doubler.
- **Vue Backlinks par mois** : frise des mois, puis pour le mois choisi
  « qui fait quoi », les cibles, les liens obtenus et les actions off-page du
  mois ; pages à pousser, règles du jeu, tous les liens, toutes les actions
  off-page (repliées).
- **`pilotage.py programme --fichier programme.json`** : surtitre,
  introduction, période et phases du programme ; la frise des phases s'affiche
  dans la synthèse et au-dessus des mois de la roadmap, alignée sur eux.
- **Charte claire et sombre** : `theme.clair` (et `theme.sombre`) font suivre
  au tableau de bord le thème du lecteur, chaque mode avec ses jetons ; jetons
  `creux`, `encre2`, couleurs d'état et `chiffre` en plus. Les valeurs sont
  filtrées (pas d'injection CSS par la charte).

### Modifié

- Mise en page : en-tête de programme (surtitre, titre, introduction, ardoise
  période / actions / décisions / mise à jour), titres et chiffres en police
  d'affiche, étiquettes en petites capitales, cartes et tableaux plus sobres,
  palette par défaut neutre en clair et en sombre, onglet choisi toujours
  visible sur mobile.
- Le contenu hôte d'une page intégrée est rendu dans une ombre (shadow DOM) :
  ses styles (`:root`, `body`) ne débordent plus sur le tableau de bord ni sur
  le thème clair.

### Ajouté aussi : veille, budget des API, agents IA

- **`pangram.py`** : mesure Pangram (détecteur d'IA) en fin de passe
  `seo-humanisation` : part IA / assistée / humaine, passages à reprendre
  avec leur ligne, passages « humanisés » repérés, `--seuil`, `--cout`.
  Clé `PANGRAM_API_KEY`, ligne dans `/seo doctor`.
- **`youtube.py`** : veille vidéo dans `seo-veille`. `videos` liste les
  dernières publications d'une chaîne (flux RSS, sans clé) ; `analyser` fait
  regarder la vidéo par Gemini (pratiques horodatées, chiffres, affirmations
  à vérifier, outils), y compris depuis une routine cloud ; `transcription`
  rend les sous-titres en Markdown horodaté (`youtube-transcript-api`,
  `YOUTUBE_PROXY_URL` quand YouTube bloque un serveur).
- **`maj_google.py`** : les mises à jour du classement Google avec leurs
  dates officielles de début et de fin, lues sur le tableau de bord Google
  Search Status (`incidents.json`, cache d'un jour) et complétées par un
  historique sourcé (`config/mises-a-jour-google.json`). `periode` dit quelle
  mise à jour recouvre une chute (marge de 7 jours), `en-cours` sort en code 1
  pendant un déploiement, `rumeurs` liste les affirmations non vérifiées à ne
  pas utiliser. Branché dans `seo-traffic-drop` et `seo-veille`.
- **`agents_ia.py`** : préparation du site aux robots et agents IA. robots.txt
  agent par agent avec la sélection de groupe de la RFC 9309, Content-Signal,
  llms.txt selon les règles Lighthouse (fausse 404 comprise), version
  Markdown de la page, ai-catalog.json, WebMCP, contenu rendu côté serveur.
  Sépare ce qui coûte de la visibilité de ce qui reste facultatif. Branché
  dans `geo-visibilite-ia` et l'audit 360.
- **`budget.py` et `hooks/budget.sh`** : plafond de dépenses des API payantes.
  Le hook estime chaque appel MCP DataForSEO (coût réel consigné après coup),
  compte les appels Ahrefs, Semrush, Firecrawl, Perplexity, Ubersuggest,
  demande une confirmation au-delà de `seuils.budget_demander_usd` et bloque
  au-delà de `seuils.budget_mensuel_usd`. Journal par projet
  (`.seo-decupler/depenses.csv`), `budget.py etat` pour le mois ; `demande.py`
  y consigne aussi ses appels.
- **`gsc.py` avec votre compte Google** : repli sur les identifiants gcloud
  (`gcloud auth application-default login`) quand aucun compte de service
  n'est configuré, `GSC_AUTH=adc` pour les forcer ; projet de quota envoyé
  dans `x-goog-user-project`. Méthode C dans `docs/MCP.md`.

- **MCP Treg et Monid** : deux routeurs d'outils payés à l'appel ajoutés au
  `.mcp.json` (15 MCP). Treg par jeton (`TREG_TOKEN`), Monid par OAuth
  (`/mcp` → Authenticate). Comptés par `budget.sh`, ligne Treg dans
  `/seo doctor`, section dans `docs/MCP.md`.

Les points sur maj_google, agents_ia, budget et gsc reprennent des idées de claude-seo v2.4.x (MIT,
Daniel Agrici), réécrites pour ce dispositif.

## 3.11.1

Les pages neuves ne partent plus en lot : elles se **programment**, espacées
de quelques jours. Et la clé IndexNow n'a plus besoin d'être recopiée.

### Ajouté

- **`wp.py publier --programmer AAAA-MM-JJTHH:MM`** : statut `future`, champ
  `date` à l'heure locale du site. Même garde-fou qu'une publication
  (`guard.py --action publier`, `--valide` en mode assisted), y compris pour
  un brouillon existant. Refusé : une date passée (WordPress publierait tout
  de suite, contrôlée avec le `gmt_offset` du site), une page déjà en ligne,
  `--statut` en même temps.
- **`wp.py calendrier --fichier plan.json`** (`--debut`, `--intervalle-jours`
  3 par défaut, `--heure` 09:00 par défaut) : programme des brouillons déjà
  dans WordPress, un tous les N jours au moins, jamais le week-end, en
  sautant les jours déjà pris par une autre programmation ; prévient si une
  semaine dépasse `cycle.pages_neuves_par_semaine_max`. Chaque brouillon est
  sauvegardé avant ; rien ne part si le garde-fou refuse un seul contenu.
- **`wp.py calendrier --suivre [--auto]`** : journalise (`page-neuve`) les
  pages programmées passées en ligne, une seule fois, et signale une
  programmation manquée (date passée, toujours « future » : WP-Cron).
  Registre : `donnees/publications-programmees.csv`.
- Règle documentée dans `seo-publication-cms` et `seo-cycle` (mode contenu,
  mode hebdo) : espacer les pages neuves, jamais un lot le même jour, pour un
  rythme régulier, le temps de vérifier chaque page et une mesure page par page.
- **`indexation.py`** : sans `INDEXNOW_KEY`, la clé est lue sur le site par
  l'extension `seo-indexnow` (`GET /wp-json/seo-indexnow/v1/etat`, champ
  `cle`, identifiants de `wp.py`), seulement si `WP_SITE_URL` vise le site
  annoncé. La clé n'est jamais affichée en entier (4 premiers caractères),
  y compris dans le message de refus du fichier de clé, qui l'affichait.
- **Plafond de KD selon l'autorité du domaine** : `seo-keyword-research`
  (étape 4) fixe le KD maximum d'un mot-clé principal d'après le DR / DA du
  site (< 20 → KD ≤ 20, 20-39 → 30, 40-59 → 45, ≥ 60 → pas de plafond dur).
  `seo-cocon-semantique` l'applique au pilier et aux satellites,
  `seo-cartographie` aux pages à créer, l'agent `seo-strategiste` à la
  création de contenu. Réglable par `seuils.autorite_domaine` et
  `seuils.kd_max` dans la config.

### Corrigé

- `indexation.py` : `http()` retente 3 fois une erreur réseau (connexion
  coupée par un proxy, délai dépassé), pause de 2 puis 4 s ; une réponse
  HTTP, même en erreur, n'est jamais retentée.

## 3.11.0

La page de suivi devient un **programme de pilotage sur plusieurs mois**, sur
le modèle d'une page de programme client. Même JSON, mêmes commandes, même
URL : une page de l'ancien format se lit et se réinjecte sans perte
(`integrer --hote <page> --etat-depuis <page>`).

### Ajouté

- **Six vues** dans `templates/pilotage.html` : Synthèse (chiffres du dernier
  bilan, compteurs, 5 décisions les plus urgentes, avancement par chantier),
  À décider (bloqué par personne attendue, puis à valider par chantier, boutons
  et remarque conservés), Roadmap (matrice chantier × mois avec comptes par
  statut, détail du mois en couloirs), Plan d'actions (recherche, filtres
  chantier / statut / mois / qui, compteur), Backlinks (`projet.liens` et
  actions off-page), Reporting (un onglet par mois, contenu hôte compris).
- **`pilotage.py mois-cible --id --mois AAAA-MM`** (ou `--retirer`) et
  `ajouter --mois-cible` : programmer une action dans un mois à venir. Une
  action validée programmée plus tard n'est pas listée par `etat --statut`
  avant son mois (`--toutes` pour la voir) : une routine ne la lance pas en avance.
- **`pilotage.py lien`** (`--url --domaine --cible --ancre --prix --attribut
  --statut --date --note`) : consigne un lien obtenu dans `projet.liens`, pour
  le reporting mensuel du netlinking ; une URL déjà consignée est mise à jour.
- `ajouter --qui` : qui porte l'action (sinon déduit d'`attend` et du statut).
- Champs facultatifs : `action.mois_cible`, `action.qui`, `projet.liens`,
  `projet.decideur`, `mois[AAAA-MM].objectif`.

### Corrigé

- `integrer` ne prend plus le code de la page pour un contenu hôte quand la
  page n'en a pas.
- À l'enregistrement depuis la page, la police de la charte du projet ne
  remplace plus celle du gabarit.
- Le texte de la page parle de la routine hebdomadaire, plus du vendredi.

## 3.10.1

- **Indexation au déploiement**, comme l'indexation instantanée de Rank Math : le
  workflow `indexation.yml` se déclenche aussi sur `deployment_status` (déploiement
  réussi en production sur Vercel, Netlify…), en plus du passage quotidien. SOP 11 :
  site déployé à la main, `indexation.py annoncer` en fin de script de déploiement.

## 3.10.0

### Ajouté

- **Indexation automatique** : `indexation.py auto` lit le sitemap (robots.txt,
  index de sitemaps) et annonce les pages dont le `lastmod` est récent ;
  gabarit `.github/workflows/indexation.yml` (chaque jour, sans rien écrire
  dans le dépôt ; secrets `GSC_SA_JSON`, `GSC_SITE_URL`, `INDEXNOW_KEY`).
- **Le constat remonte au projet** : `indexation.py suivre` regroupe les URL
  non indexées par cause (404, explorée non indexée, détectée non indexée,
  inconnue, bloquée) avec une proposition par groupe dans
  `rapports/a-valider.md`. Le script ne décide rien.
- **`docs/PRISE-EN-MAIN.md`** : trois parcours cochables (plugin en 15 min,
  premier projet en 1 h, prestataire), avec ce qu'on doit voir à chaque étape
  et un tableau « quand ça bloque ». Lien en tête du README et du manuel.

### Modifié

- **La routine hebdo passe au mercredi** (gabarit, skills seo-cycle,
  seo-pilotage, seo-nouveau-projet, SOP 11, 14, 15, 16, manuel) ; rapport le
  premier mercredi du mois. `rapport.py` déduit le jour de la routine des
  passages trouvés (mercredi par défaut) au lieu de compter les vendredis.
- SOP 15 réordonnée autour du mercredi.
## 3.9.2

Retours de decupler.com (06/10/2026).

### Ajouté

- **`scripts/liens.py`** : profil de liens DataForSEO trié entre domaines
  propres et spam automatique (score de spam ≥ 30), spam compté par mois
  d'apparition (`resume`, `domaines --json`). Le chiffre utile est celui des
  domaines propres, pas le total.
- **`gsc.py inspect --json`** : une ligne JSON par URL (verdict, couverture,
  dernier passage, canonique Google et déclarée, sitemaps, liens vers) pour
  croiser l'indexation avec un crawl.

### Corrigé

- **Une routine ne fusionne jamais sa propre PR** (`hebdo`, `_commun`,
  `rapport`, `optimisation`, `seo-pilotage`) : la fusion sans relecture est
  refusée par la politique des sessions, et la question « fusionner ? » a
  bloqué la routine du 02/10/2026. La PR devient une action `bloquee` dans
  « À décider ».

## 3.9.1

Retours d'un projet en production : cinq skills propres au projet fusionnés
dans la méthode, cinq autres allégés au profit des skills de méthode. Une
seule version de chaque savoir-faire.

### Ajouté

- **`geo-linkedin`** : articles LinkedIn (page entreprise ou profil) qui
  servent la citation par les moteurs IA et l'entité sans dupliquer le site :
  trois formats (dérivé d'une page, réponse à un prompt, newsletter),
  anti-duplication contre la page source, fiche de publication manuelle
  (aucune API ne publie d'article long), mesure par les prompts à J+30.
- **`templates/wordpress/plugins/seo-indexnow/`** : clé IndexNow servie à la
  racine et envoi à chaque publication d'un contenu public (hors noindex,
  brouillons, médias), uniquement en production ; route d'état. Testée sur un
  WordPress local.
- **Manuel** : « Comment ça marche, en deux minutes » et six tutos pas à pas
  (mettre à jour, faire remonter une amélioration, plugin du poste, nouveau
  projet, confier une tâche, état de tous les projets). Lien en tête du README.
- **Gabarit** : `CLAUDE.md` dit à Claude comment mettre à jour la méthode et y
  remonter une amélioration ; la routine `hebdo` suit l'indexation
  (`indexation.py suivre`).
- **`scripts/netlinking_score.py`** : classe les cibles d'une campagne de
  netlinking sur 100 (pertinence 40, autorité 25 et trafic 15 en échelle
  logarithmique, accessibilité 20), écarte d'office les domaines sans donnée
  (autorité 1, aucun lien), signale les cibles sans preuve mesurée. JSON ou
  CSV. Tests : `tests/test_netlinking_score.py`.
- **`scripts/photos_libres.py`** : vraies photos de lieux sur Wikimedia
  Commons, licence libre, auteur et crédit prêts à afficher ; écarte
  gravures, plans, blasons et licences non libres ; vignette à la largeur
  utile (l'original fait répondre 429). Tests : `tests/test_photos_libres.py`.
- **`scripts/rendu.py`** : rendu Chromium sans interface et sonde de
  débordement dans le DOM (la capture ne fait pas foi), cache local
  d'images et de polices, page complète ou fragment. Pour les sessions et
  routines sans MCP Chrome DevTools. Tests : `tests/test_rendu.py`.
- **`seo-programmatique`** : section « Pages ville d'un prestataire de
  service » : calibrage sur la SERP mesurée (la longueur ne décide pas, la
  preuve si), jamais d'adresse ni de clientèle locale inventée,
  `areaServed` et cadrage honnête, registres agence / consultant, page
  comparatif pour l'intention mixte, maillage à cinq liens, données et
  blocs rédigés séparés, carte de zone en SVG. Renvoi depuis `seo-local`.
- **`seo-maillage-interne`** : « Poser un lien sans abîmer le texte » :
  ancre déjà présente, jamais en contexte négatif ni dans un Hn,
  dictionnaire d'ancres, dans un lot programmé un contenu ne lie que ses
  prédécesseurs de parution, URL en 410 exclues.
- **`seo-design-pages`** : signatures d'une interface générée et détecteur
  en mode navigateur, correction à la source (`design-tokens.md`, § 5 bis) ;
  rythme vertical (§ 5 ter) ; `ch` trompeur avec certaines polices,
  plancher de 12 px ; animations en translation déclenchées au défilement,
  animation de fond (canvas) ; registre des visuels, photos Commons
  créditées, logos ramenés à une teinte, pièges `aspect-ratio` et
  sélecteur après enveloppe wpautop (`images.md`) ; la matière qui
  différencie une page service (`gabarits-par-type-de-page.md`) ; `100vw`
  et barre de défilement, `sticky` natif (`integration-plateformes.md`).

### Modifié

- **`wp.py carte`** compte les mots d'une page Elementor depuis
  `_elementor_data` quand l'API l'expose : une page riche n'y apparaît plus
  « vide » (et `seo-audit-contenu` ne la condamne plus).
- **`seo-audit-contenu`** : pages construites avec un constructeur ; portée
  réelle des motifs d'obsolescence (zones affichées et termes principaux) ;
  pages d'une extension e-commerce abandonnée ; un seul gestionnaire de
  redirections ; refonte d'un lead magnet périmé. Correction de l'exemple
  YAML : une seule barre oblique inverse, guillemets simples (l'exemple
  doublé ne trouvait jamais rien).
- **`seo-entites-triplets`** : correction du graphe côté serveur, une fois
  pour tout le site ; vérification après correction (une `Organization`,
  une `Person`, plus d'empreinte de l'extension SEO, test des résultats
  enrichis).
- **`seo-netlinking`** : ligne de base sans Ahrefs ; ceux qui rankent déjà
  sur vos requêtes en première source ; données propriétaires préalables
  aux médias à forte autorité ; prescripteurs ; format du fichier de
  cibles ; interdits de campagne (échange réciproque, annuaire généraliste,
  envoi en masse) ; statuts de suivi.
- **`seo-redaction`** : butin minimum avant d'écrire et questions de la
  SERP ; plan profond et trame d'un article expert ; longueur minimale
  quand un plancher d'occurrences et un plafond de densité s'imposent
  ensemble ; exception de la page d'accueil.
- **`seo-keyword-research`** et **`seo-opportunites`** : recherche avec le
  MCP Ubersuggest (langue et pays à chaque appel, volumes mondiaux sans
  `locId`, pas d'AI Overview exposé) ; impressions comme borne basse d'un
  volume inconnu ; filtre des termes ambigus par mot de contexte et liste
  négative.
- **`seo-publication-cms`** (`references/wordpress.md`) : contrôle après
  chaque envoi (dont le `<br />` entre deux JSON-LD et les `<p>` vides
  visibles seulement au DOM) ; capacité `unfiltered_html` exacte (éditeurs
  compris sur un site simple, corrigé aussi dans `integration-plateformes.md`) ;
  templates Elementor non relisibles, bascule `_elementor_edit_mode`,
  refonte à la même URL ; création cherchée par slug.
- **`seo-lead-magnet`** : légende des preuves chiffrées, `<p>` vides au DOM,
  gabarit sans en-tête, entrée de menu.

## 3.9.0

### Ajouté

- **Passe d'humanisation** : skill `seo-humanisation` et `scripts/humanisation.py`.
  Score des tics d'écriture générée en français (8 familles, signaux ligne par
  ligne), comparatif `--avant/--apres` qui bloque tout chiffre apparu, `--seuil`
  pour les contrôles. Marqueurs dans `config/marqueurs-ia-fr.json`, exceptions
  du projet dans `memoire/marqueurs-ia.json`. Appelée en fin de `seo-redaction`
  et dans la SOP 4. Elle rend un texte meilleur et reconnaissable comme celui du
  client ; elle ne promet pas d'être « indétectable ».
- **Indexation après publication** : `scripts/indexation.py` (`cle`, `annoncer`,
  `suivre`) : IndexNow, sitemaps resoumis par l'API, registre
  `donnees/indexation.csv`, inspection à J+3 et liste des URL à demander à la
  main. Pas d'Indexing API Google hors offres d'emploi et vidéos en direct.
- **`templates/wordpress/`** : trois extensions génériques, testées sur un
  WordPress réel avec Yoast et Rank Math. `seo-meta-rest.php` (mu-plugin :
  title, meta, requête, canonique, noindex écrivables par l'API pour Yoast,
  Rank Math et SEOPress), `seo-crawl-fix` (410 du spam par liste et motifs,
  sitemap des URL supprimées, page d'erreur légère, pagination hors limites,
  pages hors index, redirections, robots.txt, cache Elementor), `seo-entite`
  (Organisation, Personne, sameAs, identifiant unique dans le JSON-LD). README :
  incident, installation, test, désinstallation, niveau d'autonomie. `wp.py`
  renvoie vers le mu-plugin quand un champ SEO n'est pas écrit.
- **Mise à jour depuis un projet** : commande `/seo-maj` ; `projet.py remonter`
  (renvoie vers decupler-seo, sur une branche, les fichiers de méthode
  améliorés dans un projet) ; `projet.py completer` (ajoute à un projet existant
  les nouveautés du gabarit, sans rien remplacer).
- **Obsidian** : chaque projet s'ouvre comme coffre (`.obsidian/` partagé,
  `Accueil.md`, liens Markdown relatifs) ; `notes/` sert de boîte d'entrée
  humaine (`#a-traiter`, `#fait-client`), lue par la routine du vendredi.
- **SOP 15 à 17** : la semaine type, arbitrer les actions du mois (contenu,
  technique, GEO sur une même échelle), travailler avec un prestataire.
- **`docs/MANUEL.md`** : trois chemins de prise en main (essayer, rejoindre un
  projet, piloter des projets) et la circulation du savoir entre decupler-seo
  et les projets.

### Modifié

- `docs/PROJETS.md` : anatomie complète d'un projet, qui écrit quoi, skill de
  méthode ou skill `projet-`, Obsidian.
- SOP 11 : `indexation.py annoncer` puis `suivre` ; Claude in Chrome réservé à
  quelques URL, jamais en routine.

## 3.8.0

### Ajouté

- **Les 14 SOP** dans `docs/sop/` : une procédure par action (topical map,
  ligne éditoriale, brief, rédaction, on-page, maillage, entités, données
  structurées, design, intégration CMS, indexation, analyse GSC/GA4,
  visibilité IA, reporting), chacune reliée au skill qui l'exécute. Source
  unique, embarquée dans chaque projet (`.claude/decupler-seo/docs/sop/`).
- **Synchro automatique des projets** : `modele-projet/.github/workflows/sync-methode.yml`,
  installé par `init` et `adopter`. Chaque lundi, il synchronise la méthode
  depuis GitHub et ouvre une pull request si elle a changé.
- **Registre des projets** : `projets.json` et `python3 scripts/projet.py registre`
  (version embarquée de chaque projet, synchro auto présente ou non, ce qui
  est à synchroniser).
- `seo-audit-contenu` et `scripts/audit_contenu.py` : passe chaque contenu du
  site au crible (vide, mort, daté, mince, à pousser, technique) en croisant
  la carte de contenu et la Search Console.
- `seo-lead-magnet` : une page qui donne tout, ranke, et capture l'email
  (pop-up obligatoire seulement pour le trafic de campagne, livrable verrouillé).
- `scripts/similarite_lot.py` : détecte les pages trop semblables dans un lot
  (phrases communes, part de contenu unique).
- Enrichis avec ce qui a été appris sur des projets réels : `seo-entites-triplets`
  (fiche d'identité, un `@id` par entité, doublons de Person), `seo-netlinking`
  (qualification, relances), `seo-optimisation-onpage`, `seo-programmatique`,
  `seo-pilotage-notion`, `seo-publication-cms` (pièges WordPress),
  `seo-design-pages` (checklist design, intégration).

### Brief SEO/GEO

- `seo-brief` passe à **18 sections** : réponse directe de 40-60 mots
  rédigée, matrice de gap face au top 5, volumes et longue traîne tracés
  par source, **prompts IA et fan-out** (section 13), données structurées
  recommandées (14), sources et E-E-A-T à apporter (15), checklist GEO
  avant publication (16), bloc de traçabilité des données.
- `serp_concurrents.py` fonctionne **sans DataForSEO** : `--serp-firecrawl`
  (recherche Firecrawl enregistrée, PAA et AI Overview notés « non
  mesurés »), `--pages-json` (pages déjà relevées, HTML ou Markdown),
  `--questions` (PAA relevées ailleurs), `--sitemap` (pages du client
  candidates au maillage interne).
- Lecture des pages : **entités nommées** (noms propres, outils, sigles)
  par page et communes au top, **vidéos** intégrées.

## 3.7.1

### Ajouté

- Page de suivi **aux couleurs du projet** : `pilotage.py injecter --theme`
  (mode sombre ou clair, couleurs, polices Google Fonts) ; en mode sombre la
  page suit la marque quel que soit le thème du lecteur.
- `seo-publication-cms` : pièges Elementor (rendu par `_elementor_data`,
  cache, gabarit canvas), double H1 des thèmes, filet `p:empty`, politique
  de mots de passe, comptes créés par un piratage.

## 3.7.0

### Ajouté

- **Rythme hebdo par défaut** : une seule routine par projet, le vendredi
  (`routines/hebdo.md`, mode `hebdo` de `seo-cycle`). Elle contrôle le site,
  mesure, exécute les actions validées et écrit le bilan de la semaine ; le
  premier vendredi du mois, elle fait aussi le rapport et les propositions.
  Les quatre routines séparées restent possibles pour les gros sites.
- **Page de suivi en onglets par mois** : « À décider » (bloqué, puis à
  valider rangé par chantier, avec remarque pour Claude), reporting, fait,
  à faire par chantier, wins, contenus avec lien Notion, semaine par semaine.
- `pilotage.py` : statut `bloquee` (`--attend` : qui ou quoi), chantiers
  (`--chantier`), historique daté (`ajouter --date`), `mois` (bilan de la
  semaine ou du mois, rejouable sans doublon), `sauvegarder` et `restaurer`
  (copie de la roadmap dans `journal/pilotage.json`, commitée).
- `rapport.py` compte les passages hebdo (un par vendredi) au lieu des veilles
  quand le projet tourne au rythme hebdo.

## 3.6.0

### Ajouté

- Gabarit `routines/` (règles communes + veille, optimisation, contenu,
  rapport) : les consignes des routines sont versionnées dans le dépôt du
  projet, et le prompt de chaque routine se contente de les lire.
- `docs/PROJETS.md` : pièges constatés en production et « Travailler projet
  par projet » (un dépôt, une conversation, une page de suivi par projet).

### Corrigé

- `demande.py idees` : quand la base DataForSEO Labs n'a pas la langue
  demandée pour le pays du projet (anglais en France), la demande est lue
  sur le marché naturel de la langue (États-Unis pour l'anglais) au lieu
  d'échouer ; `--pays` reste prioritaire.

## 3.5.3

### Corrigé

- Les fichiers de travail du tableau de bord (`donnees/pilotage.json`,
  `donnees/actions-*.json`) sont ignorés par git : ils laissaient l'arbre
  « sale » à la fin de la routine de rapport.
- Une routine dont la fusion de PR est refusée par les permissions ne reste
  plus en attente : PR laissée ouverte, signalée dans le journal de run et sur
  la page de suivi (`seo-pilotage`, `seo-cycle`).

## 3.5.2

### Ajouté

- `pilotage.py integrer` : loge le tableau de bord dans une page de suivi qui
  existe déjà, contenu d'origine conservé ; styles isolés (préfixe `pl-`) pour
  cohabiter avec la charte de la page hôte.

## 3.5.1

### Modifié

- Une page de suivi par projet (titre propre, onglets masqués pour un seul
  projet, section « Livrables et comptes rendus ») ; `pilotage.py ajouter`
  consigne une action faite ou décidée dans n'importe quelle conversation ;
  règle anti-doublon dans `seo-pilotage`.

## 3.5.0

### Ajouté

- **Tableau de bord partagé et roadmap validée** : `scripts/pilotage.py`,
  `templates/pilotage.html` et le skill `seo-pilotage`. Une page (Artifact) pour
  tous les projets : chiffres Search Console, cartographie, et chaque mois les
  actions proposées (au plus 8, dont 3 décisions) que le client valide d'un clic.
  Les routines n'exécutent que ce qui est validé et notent le résultat.
- `rapport.py` compte les routines aussi par leurs branches.

### Modifié

- Cartographie : cannibalisation par langue ; adresses hors sitemap écartées.

## 3.4.0

### Ajouté

- **La SERP lue page par page** : `scripts/serp_concurrents.py`. Une SERP
  DataForSEO (PAA dépliées, AI Overview et ses sources, features), puis le
  top 5 lu sans dépendance : plan H1-H3, listes, tableaux, mots, FAQ,
  schémas, dates, ton. En sortie, la fourchette de longueur mesurée
  (médiane → 3e quartile), les sujets de H2 récurrents, les questions
  qu'aucun titre du top ne traite, le champ sémantique commun et, avec
  `--url`, ce qui manque à la page du client. Repli payant optionnel par
  DataForSEO pour les pages bloquées.
- **Le style du client, mesuré** : `scripts/style_maison.py` écrit
  `memoire/style.md` (adresse, personne, rythme des phrases et des
  paragraphes, lisibilité, listes, ouvertures, expressions et vocabulaire
  récurrents) ; la section « Lecture », remplie à la main, est conservée
  d'une mesure à l'autre.
- `seo-brief` construit le plan à partir des sujets récurrents et des
  gaps mesurés ; `seo-redaction` écrit dans le style mesuré et le vérifie ;
  `seo-images` couvre l'illustration d'un contenu neuf.
- **Design des pages** : skill `seo-design-pages` (gabarit par type de
  page — service, article, page locale, landing, comparatif, outil, aimant à
  leads —, placement des CTA, bannières, plan d'images, tokens, pièges
  WordPress, checklist avant publication) et 11 nouveaux composants HTML
  (hero, CTA, témoignages, aimant à leads, sommaire, chiffres clés,
  comparatif, auteur, en bref, encadrés, figure légendée).
- **Images** : `scripts/images_generer.py` (Gemini, OpenAI en repli, prompt
  tiré du style du site, jamais de texte ni de logo, alt proposé) ;
  `audit_images.py` sans dépendance (alt, dimensions, image principale en
  lazy, poids, formats, doublons).
- **Publication WordPress** : `scripts/wp.py` (vérifier, publier en
  brouillon, média, title et meta journalisés, carte des contenus,
  maillage appliqué en révision, remplacement en masse), gardé par
  `guard.py`, sauvegarde avant chaque écriture.
- **Cartographie par site** : `scripts/cartographie.py` et le skill
  `seo-cartographie`. Une ligne par page avec son mot-clé principal et son
  prompt principal ; chaque mois, la position de la page sur son mot-clé et
  la citation du prompt par ChatGPT, Gemini et Claude ; historique, section
  du rapport mensuel, export Notion.
- **Triplets et entités** : `scripts/triplets.py` et le skill
  `seo-entites-triplets`. Les faits d'une page en triplets sujet —
  prédicat — objet, vérifiés contre le registre du projet
  (`memoire/triplets.csv`, `memoire/entites.csv`), contradictions entre
  pages, fragment JSON-LD `about`/`mentions` et recherche d'identifiant
  Wikidata.
- Le mode contenu de `seo-cycle` enchaîne SERP lue, brief avec triplets,
  rédaction dans le style mesuré, design, et cinq contrôles bloquants ;
  chaque page publiée entre au journal avec les requêtes qu'elle vise.


## 3.3.0

### Ajouté

- **Idées de contenu chiffrées** : `scripts/demande.py` (volumes, idées à
  partir de graines ou du lexique du projet, SERP d'un mot-clé avec PAA,
  AI Overview et recherches associées). DataForSEO en direct, coût affiché
  à chaque appel.
- **Calendrier éditorial** : `opportunites.py --calendrier` répartit les
  sujets par semaine (80 % création, 20 % optimisation, mix
  TOFU/MOFU/BOFU réglable par projet, une seule optimisation par page),
  avec funnel, formats spéciaux et schéma conseillé par ligne.
- **Rapport mensuel par script** : `scripts/rapport.py` (clics,
  impressions, marque et hors marque, requêtes nouvelles, bilan du journal
  de mesure, décisions à valider) en Markdown et en JSON stable. La section
  « Lecture et décisions » est conservée d'un passage à l'autre.
- **Données structurées** : `schema_validate.py --socle --strict`, fiches
  entités Wikidata et déploiement dans `seo-schema-jsonld`.
- **Score on-page en 6 catégories** avec malus, mots-clés secondaires et
  mode URL ; composants HTML FAQ, bannière E-E-A-T et bannière contact.
- Brief en 14 sections (création ou optimisation), règles de rédaction
  anti-IA, politique d'occurrences du mot-clé réglable par client.

### Modifié

- `opportunites.py` : une requête visée par une page du journal (colonne
  `requete`, plusieurs requêtes séparées par `|`) n'est plus proposée « à
  créer » ; elle est rattachée à la page, et gelée si la page est en mesure.
- Meta description : zone verte 120-156 caractères partout.
- `share_of_model.py` : gabarits de prompts par langue, analyse des
  homonymes et du côté vendeur, mode `--sans-web` pour la notoriété seule.

## 3.2.0

### Ajouté

- **Classement des opportunités par client** : `scripts/opportunites.py` et
  le skill `seo-opportunites`. Score = clics mensuels gagnables × valeur du
  thème pour le client × facilité ; une action par ligne (title, enrichir,
  renforcer, consolider, créer) ; les pages en cours de mesure exclues ; la
  couverture des thèmes du métier, pour voir ce qui manque au site. Le
  lexique du métier vit dans chaque projet (`memoire/lexique.csv`).
  Utilisé par le cycle d'optimisation et le rapport mensuel.
- **Part de voix IA sur plusieurs moteurs** : `share_of_model.py` interroge
  ChatGPT et Gemini (et Claude, Perplexity si leur clé existe), recherche web
  activée, relève les sources citées et distingue visibilité et réputation.
  Sans dépendance. Perplexity devient facultatif.
- `projet.propriete_gsc` : la propriété Search Console se règle par projet,
  pour qu'un même environnement cloud serve plusieurs clients.


## 3.1.0

### Ajouté

- **Mesure branchée sur Search Console, sans dépendance** : `scripts/gsc.py`
  (performances, page, instantané hebdomadaire, groupe témoin, sitemaps,
  inspection d'URL). La clé de compte de service est signée en Python pur :
  rien à installer, y compris dans une routine cloud. `journal.py ajouter
  --auto` relève la situation de départ, `mesurer-tout --auto` juge toutes
  les modifications arrivées à échéance.
- **Skill `seo-gsc-analyses`** : 20 analyses Search Console prêtes à lancer,
  en trois familles — diagnostiquer, piloter, produire.
- **Skill `seo-benchmark`** : avant toute page, les trois meilleures pages
  concurrentes, dans chaque langue du projet ; la page ne sort que si elle
  les bat sur au moins cinq axes.
- **`scripts/controle_contenu.py`** : contrôle bloquant avant publication
  (textes provisoires, promesses invérifiables, interdits du client,
  longueurs de title et meta, H1, alt). Lit le HTML, le Markdown et le JSON
  des sites en code.
- **`scripts/seo_live.py`** : santé du site en production (robots.txt,
  sitemap, statut, noindex, canonical de chaque URL) et notification
  IndexNow.
- **`projet.py adopter`** : greffe la méthode sur le dépôt existant d'un
  site, sans rien écraser.
- **Deux modes de publication** : `cms` (API) et `depot` (branche, contrôles,
  pull request ; la fusion est la mise en ligne).
- `memoire/faits.md` dans le gabarit : les chiffres vérifiés du client, avec
  leur source, que les contenus peuvent citer.
- Tests (`tests/`, bibliothèque standard) et intégration continue : Python
  3.10 et 3.13, validation du plugin, création d'un projet de bout en bout.
- `SECURITY.md`.

### Modifié

- `seo-redaction` : passe anti-cannibalisation, thèse avant le plan, test
  anti-remplissage, singularité des pages issues d'un gabarit.
- `seo-netlinking` : ce que l'on offre en échange de chaque type de lien.
- `geo-share-of-model` : distingue la visibilité non marquée de la
  réputation de marque, trois formulations par sujet, tonalité.
- La configuration se lit avec sa structure : `publication.mode: depot` ne
  se confond plus avec le `mode` du projet.
- Le groupe témoin n'est utilisé qu'au-delà de 200 clics.

### Corrigé

- La synchronisation signale un fichier du projet qui porte le nom d'un
  fichier de méthode, au lieu de l'écraser.


## 3.0.0 — decupler-seo

Nouveau dépôt, nouveau nom de plugin : `decupler-seo`. L'installation se
fait par `/plugin install decupler-seo@decupler`.

### Ajouté — le pilotage autonome de projets

- **Gabarit de projet** (`modele-projet/`) : un dépôt privé par site, avec sa
  mémoire (`CLAUDE.md`, `memoire/marque.md`, `decisions.md`,
  `apprentissages.md`), sa configuration, son journal et ses routines.
- **`scripts/projet.py`** : `init` crée un projet, `sync` y embarque la
  méthode, `statut` vérifie sa version et son intégrité. La synchronisation
  refuse d'écraser un fichier de méthode modifié à la main dans un projet.
  Les routines ne chargeant pas les plugins, c'est ce qui leur donne accès
  à la méthode.
- **Boucle de mesure** (`scripts/journal.py`, skill `seo-journal-mesure`) :
  chaque modification est journalisée avec sa situation de départ, remesurée
  à J+28 contre un groupe témoin, jugée, et les pertes sont proposées au
  retour arrière. Les apprentissages ne sont tirés qu'à partir de trois
  mesures du même type.
- **Skill `seo-cycle`** : les quatre modes des routines — veille,
  optimisation, contenu, rapport — avec niveaux d'autonomie, plafonds et
  journal de chaque exécution.
- **Skill `seo-nouveau-projet`** et **agent `seo-manager`**.
- `docs/PROJETS.md`.


## 2.0.0 — Claude Code SEO Décupler

Refonte complète. Le dépôt devient un dispositif SEO + GEO agentique et
francophone, packagé en plugin Claude Code.

### Ajouté

**40 skills**, organisés en 7 blocs : diagnostic et technique · recherche et
stratégie · contenu · structure et échelle · GEO · autorité et acquisition ·
production et pilotage.

**14 agents spécialisés**, exécutables en parallèle : technique, performance,
contenu, rédacteur, data, SERP, schema, GEO, netlinking, frontend, crawler,
stratège, publisher, analyste concurrence.

**13 MCP préconfigurés** dans `.mcp.json` : DataForSEO, Ahrefs, Semrush,
Ubersuggest, Search Console, GA4, Firecrawl, Chrome DevTools, WordPress,
Webflow, Notion, Perplexity, Reddit. Tous optionnels, avec repli gracieux.

**15 commandes** dont un routeur `/seo` qui comprend le langage naturel.

**Mode autonome avec kill-switch à trois niveaux** — variable
d'environnement, flag de commande, configuration — et sept garde-fous durs
non désactivables.

**13 scripts d'analyse** : récupération de page, crawler, PageRank interne, scoring on-page /100,
validation de schema, analyse de redirections, validation hreflang, audit
d'images, analyse d'export Search Console, share of model, restauration CMS,
garde-fou et diagnostic.

**Pilotage Notion** : cinq bases — Leads & Prospects, Objectifs & KPI,
Roadmap SEO, Briefs & Contenus, Backlinks — alimentées automatiquement par
les skills.

**Cinq chaînes agentiques** câblées bout en bout : quick wins, brief,
article, score de visibilité IA, rapport mensuel.

### Modifié

- Tout le dépôt passe en français.
- Les 12 skills anglais de la version 1 sont remplacés.
- Publication en brouillon par défaut, même en mode autonome.

### Notes techniques

- INP est la seule métrique d'interactivité. FID n'est mentionné nulle part.
- Les dépréciations Google sont signalées : rich result HowTo (sept. 2023),
  FAQ restreint (août 2023), SpecialAnnouncement (juillet 2025).
- Seuils anti-contenu mince : alerte à 100 pages programmatiques, blocage à
  500 ; alerte à 30 pages locales, blocage à 50.
