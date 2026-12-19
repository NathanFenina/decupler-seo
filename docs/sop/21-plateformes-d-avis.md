<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 21 · Tenir les plateformes d'avis

## Critère de réussite

- **Ce qui doit sortir** : le tableau des plateformes du projet (`rapports/avis-AAAA-MM.md` : présence, note, nombre d'avis, date du dernier avis, réponses en retard), le plan de collecte du trimestre et les modèles de demande validés.
- **C'est fini quand** : chaque fiche est cohérente avec le site, chaque avis reçu a sa réponse dans les délais, la collecte du mois est faite selon le plan, et le tableau du mois est écrit.
- **Avant de rendre** : l'agent vérifie chaque point et signale en tête ce qui n'est pas tenu.

**Skills** : `geo-avis-plateformes`, `seo-local` (fiche Google), `seo-entites-triplets` · **Script** : `hors_site.py carte` (type `avis`)

**Objectif** : Être noté, récent et cohérent là où les acheteurs et les IA vérifient avant de recommander.

**Quand** : Une fois par mois (tableau, collecte, réponses), et chaque semaine pour les réponses.

**Dis à Claude** : « Fais le point avis du mois : tableau, réponses en retard, collecte. »

## Les étapes

1. **Choisir 2 à 4 plateformes**, d'après le type d'activité et le relevé IA (`hors_site.py carte`, type `avis`). Le tableau des plateformes par activité est dans `geo-avis-plateformes`.
2. **Mettre les fiches au carré** : même nom, même catégorie, même phrase de description, même prix public que le site ; liens dans `sameAs` de l'Organization.
3. **Planifier la collecte** : liste des moments de demande (mise en service, renouvellement, ticket résolu, fin de mission), 4 à 10 demandes par mois selon la taille du portefeuille, réparties dans le mois. Chaque client actif reçoit une demande par an au plus.
4. **Envoyer** avec un modèle de `geo-avis-plateformes` : 3 lignes, lien direct, sans texte suggéré. L'envoi part du compte du client ou de l'agence, jamais d'un outil qui écrit à leur place.
5. **Répondre** à chaque avis : sous 72 h pour un avis négatif ou mitigé, sous 7 jours pour un positif. Les réponses se préparent, le titulaire du compte les valide et les publie.
6. **Mesurer** : tableau mensuel par plateforme (note, nombre, avis des 90 derniers jours, dernier avis, réponses en retard) ; dans le relevé des prompts, noter si la plateforme apparaît dans les pages lues et si la marque y est nommée.
7. **Vérifier la règle** avant chaque campagne : article L111-7-2 du Code de la consommation, directive Omnibus, page officielle de chaque plateforme. Dater la vérification dans le plan.

## Ce qu'on ne fait pas

- Acheter, échanger ou rédiger un avis ; faire écrire un avis par un salarié ou un proche.
- Conditionner une remise, un cadeau ou un service à une bonne note ; ne solliciter que les clients contents.
- Supprimer ou masquer les avis négatifs, ou demander à la plateforme de le faire sans motif prévu par ses règles.
- Publier une réponse au nom du client sans sa validation.

## MCP

Aucun obligatoire. GA4 pour le trafic référent des plateformes. Firecrawl pour relire les fiches publiques.

## Livrable

`rapports/avis-AAAA-MM.md` : tableau, réponses faites et en attente, collecte du mois, effet observé dans le relevé IA.

## Pièges

- Capterra, GetApp et Software Advice partagent une base : une collecte suffit pour les trois.
- Un pic d'avis le même jour alerte les plateformes : étaler.
- Une note parfaite sur peu d'avis convainc moins qu'une note de 4,6 sur 40 avis récents.
