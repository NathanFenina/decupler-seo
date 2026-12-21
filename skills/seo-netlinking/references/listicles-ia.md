# Entrer dans les pages que lisent les IA

Les moteurs IA ne recommandent pas le meilleur prestataire : ils recommandent celui que les pages
qu'ils lisent recommandent. Ces pages sont surtout des classements « les meilleurs… », des
comparatifs, des sites d'avis, des médias spécialisés et des forums. Le site de la marque sert à
confirmer, rarement à convaincre. Le travail hors-site consiste donc à figurer, au bon endroit et
avec le bon positionnement, dans les pages que les IA ouvrent sur les questions des acheteurs.

## La boucle, outil par outil

| Quand | Geste | Outil |
|---|---|---|
| chaque mois, après le relevé IA | carte des sources : qui est lu, par type | `hors_site.py carte` |
| chaque mois | pages à viser, notées (lues dans une réponse qui ne nous nomme pas, concurrent nommé, étape du funnel) | `hors_site.py cibles [--serp "meilleurs …"]` |
| chaque semaine | lire 10 pages : déjà présents ? concurrents ? contact ? | `hors_site.py qualifier --max 10` |
| chaque semaine | écrire l'accroche de chaque page qualifiée, puis la passer à `prete` | l'agent, à la main dans `cibles.csv` |
| chaque semaine | préparer la campagne en brouillon dans Instantly, une par type de cible | `hors_site.py instantly --campagne "…" --type liste [--creer]` |
| chaque vendredi | lire et classer les réponses, brouillons des positives au lot | `hors_site.py reponses` |
| chaque semaine | voir ce qui est obtenu ou perdu | `hors_site.py suivi` |
| chaque mois | les IA nous nomment-elles davantage sur les prompts concernés ? | `suivi.py prompts`, `suivi.py rapport` |

Le relevé IA garde l'URL exacte des pages lues (colonne `pages` de `donnees/suivi-prompts.csv`,
ChatGPT, Claude et Perplexity ; Gemini ne donne que des redirections). Sans relevé, `--serp` part du
top 10 Google des requêtes « meilleurs … » de la catégorie.

## Ce que dit la carte, et le levier de chaque type

- **liste** (classement, comparatif, « alternatives à ») : demander l'ajout, avec un paragraphe prêt
  à insérer. C'est le levier le plus direct.
- **media** : données originales, avis tranché, tribune (`seo-digital-pr`).
- **avis** (G2, Capterra, Trustpilot, Appvizer…) : fiche complète et avis réels. Une présence sur ces
  plateformes multiplie les chances d'être cité.
- **forum** : réponses utiles signées (`seo-reddit-communautes`), jamais de promotion déguisée.
- **video** : une vidéo par question d'acheteur, avec transcription publiée sur le site.
- **concurrent** : une page comparative honnête sur notre site, avec notre place et pour qui.
- **officiel** : citer et lier la source dans nos pages ; elle ne se démarche pas.

## L'accroche : ce qui fait répondre

Une ligne, écrite après avoir lu la page, jamais générique :
1. ce que la page dit (le critère qu'elle utilise, le public qu'elle vise) ;
2. ce qui lui manque ou ce qui a changé (un acteur absent, un prix périmé, un critère non couvert) ;
3. ce qu'on apporte : un paragraphe prêt à insérer, avec des chiffres vérifiables et la catégorie
   d'acheteur pour laquelle on est le bon choix (pas « le meilleur »).

Interdits : « échange de liens » proposé d'entrée, superlatifs, pièce jointe, plus de 90 mots, relance
au-delà d'une. Un éditeur qui demande un paiement : la page passe en `payant` (`hors_site.py reponses`
le fait seul), on ne le relance jamais, sauf décision humaine (un lien payé porte `rel="sponsored"`).

## Les boîtes d'envoi

- Jamais l'adresse principale de la marque ni une adresse personnelle : des **domaines d'envoi
  dédiés** (variantes du nom de marque), préchauffés au moins trois semaines, avec SPF, DKIM et DMARC.
- 20 à 25 e-mails par boîte et par jour au plus (`hors_site.plafond_jour`), réponse arrêtant la
  séquence, texte brut, aucun lien de suivi.
- Les réponses arrivent dans la boîte de réception unifiée de l'outil d'envoi. Une personne désignée
  les traite chaque jour ouvré : envoyer le paragraphe, confirmer la mise en ligne, passer la ligne à
  `obtenue` (ou laisser `suivi` le constater).
- Prospection B2B par e-mail en France : autorisée sans consentement préalable si le message concerne
  la fonction de la personne, avec identification de l'expéditeur et désinscription en un clic. Les
  adresses trouvées restent hors du dépôt (`donnees/prive/`).

## Garde-fous

- `instantly --creer` crée la campagne **en brouillon**. Le lancement est un geste humain, sauf si la
  config met `autonomie.hors_site: auto` et qu'on passe `--activer`.
- Aucune prise de rendez-vous, aucune proposition de podcast, aucun prix annoncé par l'agent : ces
  réponses-là sont préparées en brouillon pour la personne qui gère la boîte.
- Liste noire par projet (`recherche/hors-site/exclus.txt`, un domaine par ligne) : concurrents
  directs, sites sensibles pour le client, médias avec lesquels une relation existe déjà.
- Pas d'échanges de liens en série : un lien réciproque n'est accepté que s'il sert le lecteur des deux
  pages, et jamais plus de quelques-uns par trimestre.
- Une page `obtenue` est revérifiée chaque semaine par `suivi` ; une présence perdue devient une
  action de relance.
