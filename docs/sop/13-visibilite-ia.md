<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 13 · Visibilité IA

## Critère de réussite

- **Ce qui doit sortir** : `donnees/ia-<mois>.csv` et le tableau de part de voix, par moteur et face aux concurrents.
- **C'est fini quand** : chaque prompt est posé à chaque moteur avec la même méthode, les relevés sont datés et versionnés dans `donnees/`, et la part de voix est comparée au mois précédent.
- **Avant de rendre** : l'agent vérifie lui-même chaque point ci-dessus et signale en tête de sa réponse ce qui n'est pas tenu.

**Skills** : `geo-share-of-model`, `geo-visibilite-ia`, `geo-citation-tracker` · **Commande** : `/seo geo <url>, ou /seo share-of-model`

**Objectif** : Savoir si ChatGPT, Gemini, Claude et Perplexity te citent, qui ils citent à ta place, et pourquoi.

**Quand** : Une fois par mois, le même jour, avec la même liste de prompts.

**Dis à Claude** : « Mesure ma part de voix dans ChatGPT et Gemini sur mes 20 prompts, et compare à mes 3 concurrents. »

## Étapes

1. La batterie : 10 questions d'acheteur au minimum, 20 au plus (une question d'acheteur par page qui rapporte : chaque prompt de plus coûte à chaque relevé), en quatre familles (découverte, comparaison, problème, marque). Les prompts principaux de ta cartographie en font partie. Chaque prompt est relié à sa page, son mot-clé et son cluster (`pipeline.py relier`).
2. L'interrogation (`share_of_model.py`) : ChatGPT et Gemini par API, avec la recherche web ; Claude et Perplexity si tu as leurs clés ; les AI Overviews par DataForSEO ou à la main.
3. Le relevé (`suivi.py prompts --repetitions 3`), prompt par prompt et moteur par moteur : cité ou non, nommé ou non, les sources, les concurrents nommés et les requêtes lancées par le moteur lui-même (fan-out observé). Le rang se lit comme indicatif : il change presque à chaque appel.
4. Le calcul : taux de citation, part de voix pondérée par le rang, par moteur, et le même calcul pour tes 3 concurrents.
5. Côté Google : `gsc.py segments` (IA générative par page) et, dans la Search Console, la part d'impressions par groupe de requêtes IA (Insights).
6. La chaîne jusqu'au lead (`pipeline.py tableau`) : chaque prompt avec sa présence, ses sources, ses leads estimés et réels, et une action du mois.
7. Pour une page précise qui n'est jamais citée, `geo-citation-tracker` réécrit sa réponse directe (voir la partie GEO).

**MCP nécessaires** : Clés OpenAI et Gemini (les deux suffisent pour commencer). Anthropic et Perplexity en option. DataForSEO pour les AI Overviews.

**Livrable** : `donnees/suivi-prompts.csv`, `donnees/pipeline-<mois>.csv` et le tableau de bord HTML : présence par moteur dans le temps, part de voix face aux concurrents, domaines cités, demandes par source, une action par prompt.

## Pièges

- Mélanger les prompts qui nomment ta marque (ta réputation) et les autres (ta visibilité).
- Changer la liste d'un mois à l'autre : on ajoute, on ne retire jamais.
- Fêter une mention inexacte. C'est un problème à corriger.
