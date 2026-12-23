# Script de Soutenance à 3 Orateurs — Projet 04 (ENSA Fès)

**Durée totale conseillée :** 12 à 15 minutes (≈ 4–5 minutes par orateur) + démonstration live (2 min).  
**Support :** `PRESENTATION_PROJET04_ENSA_FES_FR.pptx` (14 diapositives, template minimaliste générique).

---

## Répartition des rôles

| Orateur | Rôle & Thème couvert | Diapositives | Durée |
| :--- | :--- | :---: | :---: |
| **Orateur 1** | **Cadrage, Problématique & Management de projet** (Séances 1, 2, 4, 5) | Slides 1 à 4 | ~4 min |
| **Orateur 2** | **Données, Protocole Anti-Fuite, Modèles & Stabilité** (Séances 3 & 6) | Slides 5 à 10 | ~5 min |
| **Orateur 3** | **Deep Learning, Multi-Territoires, CO₂, EcoGrid/MLOps & Conclusion** (Séances 6 & 7) | Slides 11 à 14 | ~4,5 min |

---

## ORATEUR 1 — Cadrage, Objectifs & Management de Projet (Slides 1 à 4)

### Slide 1 — Page de garde
> « Bonjour à toutes et à tous. Nous allons vous présenter le **Projet 04** du module *Management de projet et transition bas-carbone*, consacré à la **prévision des consommations électriques et des émissions de CO₂ par apprentissage automatique**, avec pour territoire pilote **Tanger–Tétouan–Al Hoceïma**, et des extensions vers **Marrakech, Laâyoune et Fès–Meknès**. »

### Slide 2 — Genèse du projet & Question à résoudre
> « Un projet d'ingénierie prend naissance dans une difficulté concrète avant même d'écrire une ligne de code. Ici, le problème de terrain est clair : comment anticiper la demande électrique du lendemain (**J+1, à 24 heures**) pour éviter de démarrer tardivement des turbines de pointe coûteuses et très carbonées ?  
> Deux pièges guettent habituellement ce type de projet : d'une part les méthodes naïves manquent de précision, et d'autre part les modèles mal évalués avec des fuites d'information affichent des scores illusoires.  
> Notre question centrale est donc : *un modèle d'apprentissage automatique prévoit-il la consommation et les émissions associées plus précisément qu'une référence statistique simple, de manière stable dans le temps et lisible par un gestionnaire de réseau ?*  
> Pour rester rigoureux, nous distinguons sans ambiguïté trois natures de grandeurs : **l'observé** (mesuré en kW à Tétouan et Marrakech, et en Ampères à Laâyoune), **le calculé** (les émissions de CO₂ via des facteurs d'intensité carbone), et **le simulé** (la transposition vers Fès–Meknès sur météo réelle ERA5, car aucune régie locale ne publie de SCADA ouvert). »

### Slide 3 — Charte, Objectifs O1–O6 & Périmètre
> « Nous avons traduit cette question en **6 objectifs mesurables (O1 à O6)**, tous atteints : établir une référence solide (Naïve et SARX), comparer au moins 3 modèles sans fuite, quantifier le gain réel avec des intervalles bootstrap, vérifier la stabilité mensuelle notamment face à la canicule de juillet, évaluer le temps de calcul et la lisibilité, et enfin chiffrer les émissions de CO₂ selon 3 scénarios sourcés.  
> Côté périmètre, notre livrable couvre tout le pipeline reproductible, la plateforme Web et le cycle MLOps, tout en excluant le pilotage temps réel d'équipements SCADA industriels. »

### Slide 4 — Planification (WBS), Budget & Risques
> « L'organisation du projet s'est appuyée sur un découpage **WBS en 6 lots**, une matrice **RACI** séparant strictement la personne qui entraîne de celle qui valide le test anti-fuite, et un suivi financier réaliste : **0 MAD de CAPEX** grâce aux données ouvertes CC BY 4.0 et au matériel académique, et **35 000 MAD d'OPEX** valorisant 350 heures de travail d'équipe.  
> Enfin, nos 5 risques majeurs — notamment la fuite d'information (R1), le plafonnement estival des arbres (R2) et une coupure capteur détectée à Laâyoune (R3) — ont tous été maîtrisés ou résolus. Je passe maintenant la parole à *[Nom de l'Orateur 2]* pour les données et la modélisation. »

---

## ORATEUR 2 — Données, Protocole Anti-Fuite, Modèles & Stabilité (Slides 5 à 10)

### Slide 5 — Sources de données, Audit qualité & Choix écartés
> « Merci *[Nom de l'Orateur 1]*. Nos données proviennent de sources primaires certifiées sous licence **CC BY 4.0** : le SCADA d'Amendis pour Tétouan (2017), les compteurs 22 kV de Marrakech et Laâyoune publiés sur Zenodo (*Data in Brief* 2025), et les réanalyses ERA5 Open-Meteo pour Fès.  
> L'audit qualité a payé : sur Laâyoune, nous avons découvert **13 heures consécutives à 0.0 A** en janvier 2023 liées à une coupure capteur. Ces zéros contaminaient `lag_24` et bloquaient le gain du modèle à +0,21 %. En les filtrant et en les interpolant avant le calcul des retards, nous avons restauré un gain de +9,2 % à +12,1 %.  
> Nous assumons aussi nos **choix écartés** : pas de validation croisée aléatoire (qui détruit la causalité temporelle), pas de retards inférieurs à 24 h, et pas de conversion spéculative en CO₂ sur Laâyoune qui est mesurée en Ampères. »

### Slide 6 & 7 — Protocole expérimental J+1 & Modèles
> « Pour garantir zéro fuite d'information, nous utilisons un **découpage chronologique strict** : entraînement sur les 8 premiers mois, sélection sur les 2 mois suivants, et évaluation finale sur les derniers mois.  
> À l'instant $t$, le modèle n'a accès qu'au calendrier marocain (y compris week-ends, jours fériés et Ramadan), à la météo (degrés-jours HDD/CDD) et à des **retards strictement supérieurs ou égaux à 24 heures** (`lag_24`, `lag_48`, `lag_72`, `lag_168` et tendances différentielles).  
> Nous avons comparé deux références (Naïve 24 h et SARX) à des modèles linéaires (Ridge), des forêts aléatoires, des modèles boostés résiduels, des réseaux de neurones PyTorch et un **Ensemble SOTA Hybride**. »

### Slide 8 — Résultats Tétouan & Test Bootstrap
> « Sur la période d'essai de Tétouan, la référence naïve affiche **3 188 kW** de RMSE. La régression Ridge descend déjà à **2 095 kW (+34,3 %)**. Notre approche résiduelle (`HistGradientBoosting` et `XGBoost sur écart à la veille`) atteint **1 830 à 1 851 kW (+42 %)**, et l'**Ensemble SOTA Hybride** réalise notre meilleur score à **1 767,7 kW (+44,6 %)** avec **2,06 % de MAPE**.  
> Le test bootstrap sur 2 000 tirages confirme que ce gain face à la référence naïve est hautement significatif (intervalle `[0,53 ; 0,77]`), mais montre aussi qu'en hiver stable, l'écart face à une bonne régression linéaire (`[0,84 ; 1,10]`) reste modeste. »

### Slide 9 — Stabilité dans le temps : le décrochage de juillet
> « C'est ici que l'analyse de stabilité révèle une leçon cruciale. En validation glissante sur la canicule de **juillet**, un XGBoost standard s'effondre à **16 713 kW de RMSE** avec un biais de **-13,5 MW**, car un arbre de décision ne peut pas extrapoler au-delà des valeurs vues entre janvier et juin.  
> En prédisant l'**écart à la veille** ($\Delta_t = Y_t - Y_{t-24}$), le `ResidualModel` contourne ce plafonnement et réduit l'erreur estivale de **55 %**. »

### Slide 10 — Lisibilité & Signatures climatiques
> « Enfin, l'importance par permutation rend le modèle parfaitement lisible pour un gestionnaire de réseau : **`lag_24` explique 87,6 %** de la prévision, suivi du jour de la semaine (`5,5 %`) et des tendances 24h/7j (`4,3 %`). On observe également des signatures climatiques nettes : à Marrakech, la climatisation crée une pointe diurne à **15h00**, contre une pointe nocturne à **20h–21h** à Tétouan et Laâyoune. Je laisse la parole à *[Nom de l'Orateur 3]* pour la suite. »

---

## ORATEUR 3 — Deep Learning, Multi-Villes, CO₂, EcoGrid & Conclusion (Slides 11 à 14)

### Slide 11 — Deep Learning & Benchmark Multi-Territoires
> « Merci *[Nom de l'Orateur 2]*. Nous avons également testé des architectures neuronales profondes : un **MLP Résiduel** et un **PyTorch GRU + Multi-Head Self-Attention**.  
> Le résultat est très instructif : à Tétouan, GRU-Attention obtient **+38,4 %** seul et aide l'Ensemble SOTA à atteindre **+44,6 %**. À Fès–Meknès (sur météo ERA5), le MLP Résiduel obtient **+73,9 %** en captant la forte amplitude thermique continentale. En revanche, sur des séries plus courtes et bruitées comme Marrakech et Laâyoune, GRU-Attention surapprend et notre optimiseur SOTA lui attribue automatiquement un poids nul en validation. La complexité n'est donc retenue que lorsqu'elle prouve sa valeur hors-échantillon. »

### Slide 12 — Émissions de CO₂ & Principales incertitudes
> « Sur les 60 jours d'essai de Tétouan (92,8 GWh observés), l'erreur énergétique de notre modèle n'est que de **+1,05 %**. Mais lorsque l'on convertit cette énergie en émissions de CO₂ selon les 3 scénarios Ember et AIE (`0,596` à `0,720 kgCO₂/kWh`), l'écart entre le scénario bas et le scénario haut atteint **11 625 tonnes de CO₂**, soit **18,8 %**.  
> Autrement dit, **l'incertitude liée au mix électrique est 18 fois plus grande que l'erreur du modèle prédictif**. Pour la transition bas-carbone, décarboner le mix et écrêter la pointe solaire priment sur le sur-affinage algorithmique. »

### Slide 13 — Plateforme EcoGrid Maroc & Cycle MLOps
> « Pour rendre ces travaux directement utilisables, nous avons développé l'application Web **EcoGrid Maroc** (FastAPI + interface claire) intégrant la validation historique, un simulateur *What-If* thermique et solaire, ainsi qu'un mode **Temps Réel** connecté à la météo Open-Meteo d'aujourd'hui.  
> Et comme les régies marocaines ne publient pas encore de flux SCADA 2026 en continu, nous avons mis en place un **pipeline MLOps complet (`mlops_pipeline.py`)** : dès que de nouvelles mesures arrivent sur `/api/mlops/ingest`, le système nettoie les données, surveille la dérive sur 14 jours et déclenche un réentraînement **Champion / Challenger** qui ne promeut le nouveau modèle que s'il bat le champion en validation. »

### Slide 14 — Bilan & Réponse à la question de soutenance
> « Pour conclure et répondre directement à la question de soutenance — *L’amélioration de précision justifie-t-elle la complexité supplémentaire du modèle ?* :  
> 1. **Oui face à la référence naïve :** nous passons de 3 188 kW à 1 767,7 kW (+44,6 % sur Tétouan).  
> 2. **Non pour les modèles lourds en régime régulier :** à Marrakech et Laâyoune, une régression Ridge rapide (< 0,03 s) reste préférable.  
> 3. **Oui pour l'architecture résiduelle et l'Ensemble SOTA face aux ruptures climatiques :** ils évitent l'effondrement estival des arbres tout en conservant transparence et maîtrise des risques.  
> Nous sommes prêts pour la démonstration en direct et vos questions. Merci pour votre attention. »
