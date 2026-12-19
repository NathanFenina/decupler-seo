---
name: geo-avis-plateformes
description: >
  Présence d'un logiciel ou prestataire B2B sur G2, Capterra, Appvizer, Trustpilot, Clutch : fiches cohérentes, collecte d'avis dans les règles, réponses, mesure. Déclencher sur « G2 », « Capterra », « avis logiciel », « Trustpilot ». Avis Google local → seo-local.
---

# Plateformes d'avis : être lu là où les IA vérifient

## Critère de réussite

- **Ce qui doit sortir** : le tableau des plateformes (présence, note, nombre d'avis, date du dernier avis, cohérence de la fiche), le plan de collecte sur 90 jours et les modèles de demande d'avis.
- **C'est fini quand** : chaque fiche reprend les mêmes nom, catégorie, description, prix public et liens que le site ; la collecte respecte les règles écrites ci-dessous et celles de chaque plateforme ; les plateformes lues par les IA sur la catégorie sont repérées dans le relevé.
- **Avant de rendre** : je vérifie moi-même chaque point ci-dessus. Un point non tenu, je le corrige ou je le signale en tête de ma réponse, je ne le tais pas.

Ce que l'on sait :
- Une étude SE Ranking (novembre 2025, ChatGPT) mesure qu'un domaine présent sur Trustpilot, G2, Capterra, Sitejabber ou Yelp a environ 3 fois plus de chances d'être cité.
- L'effet existe mais reste modeste face aux mentions éditoriales (comparatifs, médias).
- Les avis confirment une recommandation. Ils la créent rarement seuls.

## 1. Où être

1. **Relevé d'abord.** `hors_site.py carte` classe les domaines lus par les IA. Le type `avis` montre quelles plateformes comptent sur la catégorie.
2. **Par type d'activité** (2 à 4 plateformes, dans cet ordre de priorité) :

   | Activité | Plateformes | Note |
   |---|---|---|
   | Logiciel SaaS B2B | G2, Capterra (GetApp et Software Advice suivent), Trustpilot, Google | Appvizer en plus pour la France |
   | Agence, conseil, prestataire B2B | Google, Clutch, Sortlist, Trustpilot | Malt pour un indépendant |
   | Commerce ou service local | Google, Pages Jaunes, plateforme du secteur | voir `seo-local` |
   | E-commerce | Google (avis marchands), Trustpilot, Avis Vérifiés | |
   | Santé, médical | Google, plateforme du secteur | règles déontologiques de la profession avant toute collecte |

3. On vise peu de plateformes, bien tenues : 2 à 4 fiches vivantes valent mieux que 10 vides.

## 2. La fiche

- Même nom, même catégorie et même phrase de description que le site et les autres fiches. C'est la cohérence d'entité que les IA croisent : voir `seo-entites-triplets`.
- Prix public ou modèle de prix, identique à la page de prix du site.
- Captures récentes, intégrations, langues, hébergement des données et conformité : ce sont les sujets que les IA cherchent en sous-recherche.
- Lien vers le site et vers la page de prix ; `sameAs` des fiches dans l'Organization du site.

## 3. Collecter dans les règles

- **France et Union européenne** :
  - interdiction des faux avis, des avis achetés et de la suppression sélective des avis négatifs (pratiques commerciales trompeuses, directive Omnibus, applicable en France depuis mai 2022) ;
  - obligation d'informer sur la façon dont les avis sont contrôlés (article L111-7-2 du Code de la consommation).
  - Vérifier la règle à jour sur legifrance.gouv.fr et sur le site de la DGCCRF avant chaque campagne, et dater la vérification dans le plan.
- **Chaque plateforme** a ses propres règles d'incitation. Certaines acceptent une carte cadeau neutre, proposée pour tout avis, positif ou négatif. D'autres l'interdisent. On lit la page officielle de la plateforme et on note la date.
- **Moments de demande** :
  - après une réussite visible (mise en service, renouvellement, ticket résolu) ;
  - jamais en masse le même jour ;
  - jamais seulement aux clients contents.
- **Le message** : 3 lignes, le lien direct vers le formulaire de la plateforme, sans texte suggéré.
- **Cadence** : 4 à 10 demandes par mois selon le portefeuille, étalées sur le mois ; un client reçoit une demande par an au plus, une relance au plus 7 jours après.
- **Modèles** (à adapter au ton de `memoire/marque.md`, validés une fois par le titulaire du compte) :
  - après une mise en service : « Bonjour <prénom>, ça fait un mois que <produit> tourne chez vous. Si vous avez 3 minutes, votre avis sur <plateforme> aide d'autres équipes à choisir : <lien>. Positif ou non, il nous sert. »
  - après un ticket résolu : « Merci pour votre patience sur <sujet>. Si vous voulez dire comment ça s'est passé, c'est ici : <lien>. »
  - fin de mission (agence) : « La mission <nom> se termine. Votre avis sur <plateforme> compte pour nous, quel qu'il soit : <lien>. »
  - relance unique : « Je me permets une seule relance : <lien>. Sans réponse, je ne reviens pas vers vous. »

## 4. Répondre

- Une réponse pour chaque avis négatif, sous 72 h. On reconnaît le problème, on dit ce qui a changé, et on donne un contact.
- Une réponse à chaque avis positif sous 7 jours, courte ; quand il cite un cas d'usage, on reprend le cas (c'est du texte que les IA lisent).
- Avis faux ou hors sujet : signalement à la plateforme avec le motif prévu par ses règles, réponse factuelle en attendant.
- La réponse est préparée par l'agent et publiée par le titulaire du compte, jamais en son nom sans validation.

## 5. Mesurer

- Tableau mensuel par plateforme : note, nombre d'avis, avis des 90 derniers jours (récence), date du dernier avis, réponses en retard. Gabarit : SOP 21 (`docs/sop/21-plateformes-d-avis.md`).
- Seuils d'alerte : aucun avis depuis 90 jours, une réponse en retard, une note qui perd 0,2 point sur le trimestre.
- Relevé IA mensuel : les fiches apparaissent-elles dans les pages lues ? La marque est-elle nommée quand elles le sont ?
- Trafic référent des plateformes (GA4) et demandes qui les citent.

## Interdits

- Rédiger un avis à la place d'un client, acheter des avis, en échanger.
- Demander un avis contre une remise conditionnée à une bonne note.
- Faire écrire un avis par un salarié, un proche ou un partenaire sans le dire ; masquer ou trier les avis négatifs.
- Contacter un client sans base légale de prospection (voir la règle B2B de la CNIL dans `seo-netlinking/references/listicles-ia.md`).
