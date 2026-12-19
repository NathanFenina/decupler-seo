# Carte des skills

Générée par `scripts/carte_skills.py` : ne pas éditer à la main (le test
`test_carte_skills.py` vérifie qu'elle est à jour). Une ligne par skill : quand
s'en servir, sa frontière avec le skill voisin, et qui le cite (SOP, commandes,
agents, autres skills). Pour un projet : `carte_skills.py --projet <dossier>`.

## GEO — moteurs IA

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `geo-avis-plateformes` | Présence d'un logiciel ou prestataire B2B sur G2, Capterra, Appvizer, Trustpilot, Clutch : fiches cohérentes, collecte d'avis dans les règles, réponses, mesure. | — | 3 · 0 · 0 · 1 |
| `geo-citation-tracker` | Explique pourquoi une page précise n'est pas citée par ChatGPT, Perplexity, Claude ou les AI Overviews alors qu'elle se classe : accès des robots IA, index propre à chaque moteur (Bing pour ChatGPT), réponse directe, citabilité, entités ; puis réécrit le passage. | un audit IA du site entier → `geo-visibilite-ia` | 2 · 1 · 0 · 4 |
| `geo-declinaison` | Transforme une prise de parole (vidéo face caméra, webinaire, newsletter, entretien) en 15 à 25 contenus : page du site, FAQ, posts LinkedIn, version web de la newsletter, formats courts, script YouTube. | — | 0 · 0 · 0 · 1 |
| `geo-linkedin` | Prépare des articles LinkedIn (page entreprise, profil, newsletter) qui renforcent l'entité de la marque dans les IA sans dupliquer le site : angle propre, faits de memoire/faits.md, liens, fiche de publication. | — | 0 · 1 · 0 · 1 |
| `geo-llms-txt` | Pose l'infrastructure d'accès des IA : robots.txt par robot (OAI-SearchBot, Claude-SearchBot, PerplexityBot, GPTBot…), llms.txt (priorité basse), identité de l'entité et Wikidata. | le balisage JSON-LD d'une page → `seo-schema-jsonld` ; le balisage
  JSON-LD d'une page → `seo-schema-jsonld` | 2 · 1 · 0 · 4 |
| `geo-share-of-model` | Mesure la part de voix d'une marque dans les réponses des IA sur une batterie de prompts, moteur par moteur et face aux concurrents, puis la suit dans le temps. | le suivi mensuel cartographie + positions → `seo-suivi-mensuel` ; le suivi mensuel
  cartographie + positions → `seo-suivi-mensuel` | 3 · 1 · 0 · 9 |
| `geo-visibilite-ia` | Audit de visibilité d'un site dans les moteurs IA (ChatGPT, Perplexity, AI Overviews, Gemini, Claude) : score GEO /100, analyse par moteur, concurrents, quick wins 30 jours, feuille de route 90 jours. | une seule page → `geo-citation-tracker` ; une seule page → `geo-citation-tracker` | 2 · 2 · 0 · 1 |

## Autres

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `geo-guides-piliers` | Conçoit et publie les guides de fond d'un site : manifeste (pilier de positionnement), étude originale avec données ouvertes, guides satellites (listicle, avis, comparatif). | — | 0 · 0 · 0 · 0 |
| `seo-suivi-mensuel` | Suivi mensuel d'un projet, du prompt au lead : positions réelles des mots-clés de la cartographie, présence sur 10 à 30 prompts validés (essais répétés, fan-out observé), puis chaîne prompt → mots-clés → cluster → page → leads GA4 et CRM → valeur. | — | 0 · 0 · 0 · 2 |

## Diagnostic et technique

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-audit-360` | Audit SEO complet d'un site : crawl, technique, contenu, E-E-A-T, schema, performance, maillage, IA, par agents en parallèle, avec score de santé /100 et plan priorisé. | une page → `seo-optimisation-onpage` ; une page → `seo-optimisation-onpage` | 0 · 2 · 0 · 2 |
| `seo-audit-contenu` | Donne à chaque page publiée un verdict et une action (supprimer en 410, rediriger, fusionner, mettre à jour, enrichir, garder) d'après Search Console sur 180 jours et des signaux d'obsolescence, sans rien modifier. | — | 0 · 0 · 0 · 2 |
| `seo-core-web-vitals` | Mesure les Core Web Vitals réels (LCP, INP, CLS) avec Chrome DevTools, trouve la cause de chaque métrique dégradée et applique les correctifs front. | — | 0 · 1 · 0 · 0 |
| `seo-crawl-architecture` | Crawle un site et cartographie son architecture : profondeur, pages orphelines, culs-de-sac, autorité interne, budget de crawl, plan de restructuration. | la carte mot-clé par page → `seo-cartographie` | 0 · 1 · 0 · 1 |
| `seo-indexation` | Diagnostique et corrige l'indexation : pages découvertes ou explorées non indexées, sitemaps, robots.txt, canonicals, duplication, budget de crawl. | — | 2 · 1 · 0 · 4 |
| `seo-migration` | Pilote une refonte ou une migration sans perte de trafic : inventaire, plan et mapping de redirections 301, checklists avant et après mise en ligne, surveillance J+1 à J+90. | — | 0 · 1 · 0 · 2 |
| `seo-onboarding` | Point d'entrée du plugin : diagnostique ce qui est branché, dit quoi connecter en premier et pourquoi, configure le projet, lance la première action utile. | — | 0 · 2 · 0 · 1 |
| `seo-technique-autofix` | Audit technique et correctifs appliqués : robots.txt, sitemaps, canonicals, redirections, balises, hreflang, headers, données structurées ; génère le patch, l'applique dans le dépôt ou le CMS, vérifie. | l'indexation seule → `seo-indexation` ; l'indexation seule → `seo-indexation` | 0 · 2 · 0 · 3 |
| `seo-veille` | Surveillance continue d'un site (positions, indexation, erreurs, Core Web Vitals, liens perdus, mises à jour Google, concurrents) avec alerte et diagnostic ; veille vidéo YouTube. | — | 0 · 2 · 0 · 1 |
| `seo-veille-qualite` | Chaque mois, relit les pages publiées face à la SERP du moment : note sur 100, historique, pages faibles d'abord, corrélation avec J+28. | — | 0 · 0 · 0 · 1 |

## Contenu

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-benchmark` | Avant de créer ou refondre une page, relève les 5 meilleures pages concurrentes sur sa requête et fixe la grille « faire mieux » (battre la meilleure sur au moins 5 axes). | une analyse de concurrents à l'échelle du site → `seo-competitor-gap` ; une analyse de concurrents à l'échelle du site → `seo-competitor-gap` | 2 · 1 · 1 · 6 |
| `seo-brief` | Produit le brief SEO/GEO d'une page, création ou optimisation : SERP et top 5 mesurés, intention, carte des entités, information gain, plan Hn, réponse directe et FAQ rédigées, fan-out, schema, maillage. | rédiger le texte → `seo-redaction` ; rédiger le texte → `seo-redaction` | 2 · 2 · 0 · 11 |
| `seo-comparatifs` | Produit des pages comparatives et « alternatives à X » à intention commerciale : critères explicites, tableau, méthodologie et positionnement honnêtes, schema adapté. | — | 0 · 1 · 0 · 2 |
| `seo-copywriting` | Écrit ou réécrit une page commerciale (offre, service, landing) qui convertit sans perdre le SEO : top 5 lu, gap sémantique, bénéfices, preuves, objections, CTA, score copywriting.py. | — | 1 · 1 · 0 · 0 |
| `seo-eeat` | Évalue et renforce les signaux E-E-A-T d'une page ou d'un site (expérience, expertise, autorité, confiance) selon les Quality Rater Guidelines : note /40, verdict et correctifs localisés. | — | 2 · 1 · 0 · 5 |
| `seo-faq-paa` | Génère une FAQ (4-6 questions, 8-12 sur un pilier) à partir des PAA réels, de Reddit et des objections, avec réponses citables de 40-80 mots et le FAQPage correspondant. | — | 0 · 1 · 0 · 4 |
| `seo-humanisation` | Dernière passe sur un texte français : retire les tics d'écriture générée (vocabulaire de modèle, triades, tirets cadratins, ton promo, conclusions-résumés) sans toucher au fond, aligné sur memoire/style.md, avec score par script et contrôle qu'aucun chiffre n'apparaît. | — | 2 · 1 · 0 · 2 |
| `seo-lead-magnet` | Crée ou refond une page lead magnet (guide, kit, modèles contre un email) qui ranke et capture : mot-clé et prompt principaux, preuves réelles, livrable téléchargeable, formulaire qui ne cache jamais le contenu à Google, parcours vérifié. | — | 0 · 0 · 0 · 1 |
| `seo-meta-serp` | Optimise title et meta description pour le clic et la citation par les IA : 3 variantes de title, 2 de meta, largeur en pixels, aperçu SERP, recommandation ; une page ou un lot. | — | 2 · 1 · 0 · 5 |
| `seo-optimisation-onpage` | Audite une page existante face à un mot-clé (score /100, feux, entités, Search Console, maillage entrant) puis livre la version optimisée, prête à coller. | — | 2 · 2 · 0 · 10 |
| `seo-redaction` | Rédige tout article, page ou texte web, même sans brief, optimisé SEO et GEO dans un style humain : recherche avant écriture, zéro chiffre inventé, entités couvertes, passages citables, FAQ, relecture. | — | 2 · 2 · 0 · 14 |

## Recherche et stratégie

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-cartographie` | Tient la cartographie du site : pour chaque page, un mot-clé principal et un prompt principal, suivis chaque mois (position, citation par les IA, action), avec alerte de cannibalisation et export Notion. | le crawl de l'architecture → `seo-crawl-architecture` ; le crawl de l'architecture → `seo-crawl-architecture` | 2 · 1 · 0 · 7 |
| `seo-cocon-semantique` | Conçoit l'architecture éditoriale : silos, pages piliers et satellites, cocon sémantique, maillage entre niveaux et calendrier de production. | choisir les mots-clés → `seo-keyword-research` | 2 · 1 · 0 · 1 |
| `seo-competitor-gap` | Analyse concurrentielle SEO et GEO à l'échelle du site : écarts de mots-clés et de contenus, formats, liens, visibilité IA comparée, matrice et plan d'attaque 90 jours. | une seule page → `seo-benchmark` | 0 · 1 · 0 · 2 |
| `seo-gsc-analyses` | Bibliothèque de 21 analyses Search Console, chacune pour une question : déclin, gagnants et perdants, requêtes émergentes, saisonnalité, incident avant/après, cannibalisation, CTR anormal, pages à créer, consolidation. | une chute brutale à diagnostiquer → `seo-traffic-drop` ; une chute brutale à diagnostiquer → `seo-traffic-drop` | 2 · 1 · 0 · 4 |
| `seo-keyword-research` | Recherche de mots-clés : expansion, volumes, difficulté, filtrage du bruit, mot-clé pivot, intention et étape du tunnel, risque zero-click, cannibalisation, arbitrage créer / optimiser / ignorer. | prioriser par valeur business → `seo-opportunites` ; prioriser par valeur business → `seo-opportunites` | 2 · 1 · 1 · 3 |
| `seo-opportunites` | Classe les opportunités SEO d'un client par ce qu'elles rapportent (clics gagnables × valeur du thème × facilité) : page, action, étape du funnel, gain estimé, thèmes non couverts, calendrier éditorial, mode budget réduit. | — | 3 · 1 · 0 · 3 |
| `seo-quick-wins` | Trouve dans Search Console les pages en position 5-20 à fortes impressions, mesure l'écart avec le top 3 et donne les corrections exactes pour les faire monter. | — | 3 · 2 · 0 · 5 |
| `seo-serp-analysis` | Analyse une SERP en direct : qui ranke et pourquoi, intention dominante, features (featured snippet, PAA, AI Overview, local pack), format attendu, difficulté réelle. | un brief complet → `seo-brief` ; un brief
  complet → `seo-brief` | 2 · 1 · 0 · 4 |
| `seo-traffic-drop` | Diagnostique une chute de trafic organique : datation, segment touché, arbre de causes (technique, mise à jour Google, saisonnalité, positions, AI Overviews, concurrence) et plan de récupération. | — | 0 · 1 · 0 · 3 |

## Pilotage autonome

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-cycle` | Le cycle SEO autonome d'un projet, lancé par les routines : mode hebdo (contrôle, actions validées, mesure, bilan) ou modes veille, optimisation, contenu, rapport ; décide sur Search Console, agit dans les limites d'autonomie, journalise. | — | 3 · 1 · 0 · 1 |
| `seo-journal-mesure` | Journalise chaque modification SEO publiée, la remesure à J+28 contre un groupe témoin, rend un verdict (gain, neutre, perte), propose le retour arrière et tire les apprentissages du site. | — | 3 · 1 · 1 · 7 |
| `seo-nouveau-projet` | Crée un projet SEO piloté en autonomie : dépôt privé depuis le gabarit, mémoire (CLAUDE.md, marque, décisions), méthode embarquée, configuration, routines prêtes à créer. | — | 0 · 1 · 0 · 0 |
| `seo-pilotage` | Page de suivi d'un projet et sa roadmap validée par le client : propositions du mois, validation, exécution par les routines, statut « faite » avec le lien du résultat, règle anti-doublon entre conversations. | — | 4 · 0 · 0 · 4 |

## Production et pilotage

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-dashboard` | Génère un tableau de bord SEO en HTML autonome (KPI, évolutions, pages à travailler, score GEO), publiable en artifact ou par email. | la roadmap validée d'un projet → `seo-pilotage` ; la roadmap validée d'un
  projet → `seo-pilotage` | 2 · 1 · 0 · 2 |
| `seo-ecommerce` | SEO e-commerce : architecture catégories et produits, facettes et gonflement d'index, fiches produit, ruptures et produits supprimés, pagination, schema Product, cannibalisation catégorie/produit. | — | 0 · 1 · 0 · 0 |
| `seo-pilotage-notion` | Crée et alimente dans Notion les bases de pilotage SEO (leads, objectifs, roadmap, contenus, backlinks) pour un client qui travaille dans Notion ; le dépôt reste la mémoire. | la roadmap validée d'un projet → `seo-pilotage` ; la roadmap validée d'un projet → `seo-pilotage` | 0 · 2 · 0 · 1 |
| `seo-publication-cms` | Publie et met à jour du contenu sur WordPress (scripts/wp.py), Webflow ou un CMS par API : brouillon par défaut, révision pour une page en ligne, sauvegarde avant écriture, journal de mesure. | — | 2 · 2 · 1 · 5 |
| `seo-reporting` | Produit le rapport SEO mensuel : chiffres calculés par rapport.py (Search Console, journal, routines), lecture rédigée (causes, ce qui a marché, ce qu'on arrête, 5 actions), santé du schema, exactitude de l'entité dans les IA. | — | 2 · 2 · 0 · 4 |

## Structure et échelle

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-design-pages` | Conçoit le design d'une page qui convertit : gabarit par type de page, nombre et place des CTA, bannières (contact, confiance, témoignages, lead magnet), plan d'images, règles mobile, accessibilité et checklist avant publication. | coder la page → `seo-page-builder-html` ; coder
  la page → `seo-page-builder-html` | 2 · 1 · 2 · 8 |
| `seo-entites-triplets` | Rend les faits clés d'une page extractibles : triplets sujet — prédicat — objet, entités reliées à Wikidata par about / mentions / sameAs, une seule valeur par fait sur tout le site (registre memoire/entites.csv et triplets.csv, contrôle par script). | le graphe JSON-LD complet → `seo-schema-jsonld` ; le graphe JSON-LD complet → `seo-schema-jsonld` | 3 · 1 · 2 · 10 |
| `seo-hreflang-i18n` | Audite et génère le hreflang des sites multilingues ou multi-pays : liens retour, x-default, codes langue-région, architecture (ccTLD, sous-domaine, sous-dossier), erreurs Search Console. | — | 0 · 1 · 0 · 1 |
| `seo-images` | Audite et optimise les images (poids, formats, dimensions, alt, lazy loading, LCP, CLS, sitemap images) et prévoit l'illustration d'un contenu neuf. | le plan d'images d'une maquette → `seo-design-pages` ; le plan d'images
  d'une maquette → `seo-design-pages` | 0 · 1 · 0 · 2 |
| `seo-maillage-interne` | Conçoit et applique le maillage interne : orphelines, flux d'autorité vers les pages qui convertissent, liens entrants dosés selon la force de la page (maillage_entrant.py), ancres variées, profondeur. | — | 2 · 1 · 0 · 6 |
| `seo-page-builder-html` | Code des pages HTML complètes et responsive, prêtes à coller dans Elementor, Webflow, WordPress ou un site statique : sections, tableaux, CTA, FAQ dépliable, schema intégré, sans dépendance. | concevoir la maquette → `seo-design-pages` ; concevoir la maquette → `seo-design-pages` | 2 · 2 · 0 · 6 |
| `seo-programmatique` | Conçoit, génère et audite des pages à l'échelle depuis une source de données : motifs d'URL, gabarits, variables, garde-fous anti-contenu mince, maillage automatique, canonical ; bloque au-delà des seuils sans audit. | — | 0 · 1 · 0 · 2 |
| `seo-schema-jsonld` | Définit, génère, valide et déploie le JSON-LD d'un site : un @graph par page, socle Organization + WebSite identique partout, nœuds par type de page, identité de l'organisation, pièges et dépréciations Google, contrôle par schema_validate.py. | — | 2 · 1 · 0 · 13 |

## Autorité et acquisition

| Skill | Quand s'en servir | Pas pour… | Cité par (SOP · cmd · agents · skills) |
|---|---|---|---|
| `seo-digital-pr` | Conçoit des contenus qui attirent liens et citations (études de données, baromètres, outils gratuits, classements) et pilote leur diffusion presse et communautés. | la prospection de liens → `seo-netlinking` ; la
  prospection de liens → `seo-netlinking` | 0 · 1 · 0 · 2 |
| `seo-local` | SEO local : fiche Google Business Profile, NAP cohérent, citations, avis, pages ville sans doorway pages, schema LocalBusiness, pack local. | des centaines de pages générées → `seo-programmatique` ; des centaines de pages générées → `seo-programmatique` | 2 · 1 · 0 · 3 |
| `seo-netlinking` | Pilote une campagne de netlinking : audit du profil de liens, prospection qualifiée et notée, prises de contact rédigées, suivi des liens obtenus, perdus et toxiques. | attirer des liens par un contenu → `seo-digital-pr` ; attirer des liens par un contenu → `seo-digital-pr` | 2 · 2 · 1 · 5 |
| `seo-reddit-communautes` | Repère les discussions Reddit, Quora et forums utiles à la citation par les IA et au trafic, les note et rédige des réponses honnêtes prêtes à publier (jamais automatiquement) ; extrait le vocabulaire réel de l'audience. | — | 0 · 1 · 0 · 1 |

## À traiter

### Doublons possibles (descriptions proches, sans frontière écrite)

_(aucun)_

### Skills cités nulle part

- `geo-guides-piliers` : le relier dans une SOP ou une commande, ou le retirer s'il ne sert pas

### Sans frontière « Pas pour … »

36 skill(s) : `geo-avis-plateformes`, `geo-declinaison`, `geo-guides-piliers`, `geo-linkedin`, `seo-audit-contenu`, `seo-comparatifs`, `seo-copywriting`, `seo-core-web-vitals`, `seo-cycle`, `seo-ecommerce`, `seo-eeat`, `seo-faq-paa`, `seo-hreflang-i18n`, `seo-humanisation`, `seo-indexation`, `seo-journal-mesure`, `seo-lead-magnet`, `seo-maillage-interne`, `seo-meta-serp`, `seo-migration`, `seo-nouveau-projet`, `seo-onboarding`, `seo-opportunites`, `seo-optimisation-onpage`, `seo-pilotage`, `seo-programmatique`, `seo-publication-cms`, `seo-quick-wins`, `seo-redaction`, `seo-reddit-communautes`, `seo-reporting`, `seo-schema-jsonld`, `seo-suivi-mensuel`, `seo-traffic-drop`, `seo-veille`, `seo-veille-qualite`
