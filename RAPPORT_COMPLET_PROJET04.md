# Rapport Détaillé d'Ingénierie — Projet 04 : Prévision des Consommations Électriques et des Émissions par Apprentissage Automatique

**Établissement :** École Nationale des Sciences Appliquées de Fès (ENSA Fès)  
**Module :** Management de projet et transition bas-carbone (Filière Génie Informatique & Intelligence Artificielle)  
**Territoire pilote :** Tanger–Tétouan–Al Hoceïma (Tétouan)  
**Territoires d'extension & de transposition :** Marrakech–Safi, Laâyoune–Sakia El Hamra, Fès–Meknès  

---

## Table des matières
1. [Contexte, Diagnostic Initial et Charte de Projet (Séance 1)](#1-contexte-diagnostic-initial-et-charte-de-projet-séance-1)
2. [Périmètre, Parties Prenantes et Exigences (Séance 2)](#2-périmètre-parties-prenantes-et-exigences-séance-2)
3. [Faisabilité, Repérage des Données et Audit Qualité (Séance 3)](#3-faisabilité-repérage-des-données-et-audit-qualité-séance-3)
4. [Organisation de la Réalisation : WBS, RACI et Risques (Séance 4)](#4-organisation-de-la-réalisation-wbs-raci-et-risques-séance-4)
5. [Appréciation des Moyens et Bénéfices : CAPEX / OPEX (Séance 5)](#5-appréciation-des-moyens-et-bénéfices-capex--opex-séance-5)
6. [Protocole Expérimental, Modélisation et Résultats Certifiés (Séance 6)](#6-protocole-expérimental-modélisation-et-résultats-certifiés-séance-6)
7. [Architecture Complète de l'Application Web et de l'API](#7-architecture-complète-de-lapplication-web-et-de-lapi)
8. [Synthèse Critique, Limites et Réponse de Soutenance (Séance 7)](#8-synthèse-critique-limites-et-réponse-de-soutenance-séance-7)

---

## 1. Contexte, Diagnostic Initial et Charte de Projet (Séance 1)

### 1.1 Problématique métier
La planification journalière d'un réseau de distribution électrique repose sur la capacité à anticiper la courbe de charge à horizon **J+1 (24 heures)** afin d'optimiser l'appel aux moyens de production, de limiter le recours aux turbines de pointe fortement carbonées et de coordonner l'intégration des énergies renouvelables (solaire photovoltaïque diurne).

Toutefois, l'usage de modèles d'apprentissage automatique dans le secteur énergétique souffre fréquemment de deux écueils :
1. **Des fuites d'information (*data leakage*)** : utilisation de retards inférieurs à 24 h ou de découpages aléatoires mélangeant passé et futur, produisant des scores artificiellement optimistes inutilisables en exploitation.
2. **Une opacité décisionnelle** : incapacité à prouver qu'un algorithme complexe surpasse réellement une référence statistique simple, ou effondrement brutal lors de ruptures climatiques (canicules estivales).

### 1.2 Question centrale du projet
> *Sur les données historiques de Tétouan et d'autres territoires marocains, un modèle d’apprentissage automatique prévoit-il la consommation d’électricité (et, par conversion, les émissions de $\text{CO}_2$ associées) plus précisément qu’une référence statistique simple, d’une manière stable dans le temps et suffisamment interprétable pour être utilisée par un gestionnaire de réseau ?*

### 1.3 Distinction stricte : Observé, Calculé et Simulé
Conformément aux exigences méthodologiques du module :
* **Grandeurs physiques mesurées (observées) :**
  * Puissance active horaire en **kilowatts ($\text{kW}$)** pour Tétouan (SCADA Amendis) et Marrakech (compteurs 22 kV).
  * Courant électrique en **ampères ($\text{A}$)** sur 5 départs 22 kV pour Laâyoune.
* **Grandeurs calculées :**
  * Émissions de gaz à effet de serre ($\text{tCO}_2$) obtenues par multiplication de l'énergie prévue ($\text{kWh}$) par un facteur d'intensité carbone du mix électrique ($\text{kgCO}_2/\text{kWh}$).
* **Grandeurs simulées (transposition territoriale) :**
  * Série de charge de **Fès–Meknès** générée par transfert méthodologique (`train_fes_transfer.py`) à partir des **données météorologiques réelles ERA5 2023** ($-1.2^\circ\text{C}$ à $+46.3^\circ\text{C}$), en l'absence de jeu SCADA public publié par la RADEEF ou l'ONEE.

### 1.4 Objectifs mesurables (O1 à O6)

| Code | Objectif | Critère de vérification | Statut |
| :---: | :--- | :--- | :---: |
| **O1** | Établir des références solides | MAE & RMSE de la persistance Naïve 24 h et d'une référence statistique forte (SARX) | **Atteint** |
| **O2** | Comparer $\ge 3$ modèles sans fuite | Régression Ridge, Forêt Aléatoire, XGBoost, XGBoost Résiduel, HistGradientBoosting Résiduel sous protocole J+1 | **Atteint** |
| **O3** | Quantifier l'apport réel | Réduction relative du RMSE vs Naïve (jusqu'à **+42,6 %** sur Tétouan) avec validation bootstrap | **Atteint** |
| **O4** | Évaluer la stabilité temporelle | Analyse mensuelle et résolution du décrochage estival de juillet via `ResidualModel` | **Atteint** |
| **O5** | Évaluer le coût et l'interprétabilité | Temps d'entraînement $< 4\ \text{s}$ et importance par permutation | **Atteint** |
| **O6** | Estimer les émissions $\text{CO}_2$ | Comparaison sur 3 scénarios AIE/Ember (Bas `0.596`, Central `0.658`, Haut `0.720` $\text{kgCO}_2/\text{kWh}$) | **Atteint** |

---

## 2. Périmètre, Parties Prenantes et Exigences (Séance 2)

### 2.1 Parties prenantes
* **Gestionnaires de réseau (Amendis, RADEEMA, ONEE, RADEEF) :** besoin de prévisions fiables à J+1 et d'intervalles de confiance pour le pilotage des transformateurs.
* **Collectivités territoriales & Décideurs bas-carbone :** besoin d'outils de simulation thermique (*What-If*) et d'évaluation de l'impact du mix électrique et de l'écrêtement solaire.
* **Équipe d'ingénierie ENSA Fès :** conception, audit des données, modélisation reproductible et déploiement.

### 2.2 Exigences fonctionnelles et techniques (E1–E6)
* **E1 (Anti-fuite) :** Aucune variable explicative ne doit utiliser d'information postérieure à $t - 24\ \text{h}$ pour les grandeurs de charge.
* **E2 (Reproductibilité) :** Scripts d'entraînement autonomes (`train_tetouan.py`, `train_multi_city.py`, `train_fes_transfer.py`) régénérant les artefacts `.joblib`, `.csv` et `.json`.
* **E3 (Transparence des unités) :** Séparation stricte entre `kW` (Tétouan, Marrakech, Fès) et `A` (Laâyoune, sans conversion spéculative en $\text{CO}_2$).
* **E4 (Incertitude) :** Fourniture systématique d'intervalles de prévision à 90 % ($\pm 1.645 \times \text{RMSE}_{\text{essai}}$).
* **E5 (Accessibilité) :** API REST documentée (OpenAPI/Swagger) et tableau de bord Web interactif.
* **E6 (Traçabilité) :** Distinction visuelle permanente entre données observées et données simulées.

---

## 3. Faisabilité, Repérage des Données et Audit Qualité (Séance 3)

### 3.1 Inventaire des sources primaires

| Territoire | Source & Référence | Période | Résolution brute | Volume horaire | Unité | Licence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Tétouan** | UCI n° 849 — Amendis SCADA (*Salam & El Hibaoui, IEEE WINCOM 2018*) | 01/01/2017 – 30/12/2017 | 10 min (52 416 pts) | 8 545 h | `kW` | CC BY 4.0 |
| **Marrakech** | Zenodo `16423697` / *Data in Brief* 2025 (*Bensalah et al.*) | 09/01/2023 – 08/01/2024 | 30 min (17 501 pts) | 8 567 h | `kW` | CC BY 4.0 |
| **Laâyoune** | Zenodo `16423697` / *Data in Brief* 2025 (*Bensalah et al.*) | 14/09/2022 – 14/09/2023 | 10 min (88 890 pts) | 8 575 h | `A` | CC BY 4.0 |
| **Fès–Meknès** | Open-Meteo Archive API (Réanalyse ERA5) | 01/01/2023 – 31/12/2023 | 1 h (8 760 pts) | 8 569 h | `kW` *(simulé)* | CC BY 4.0 |

### 3.2 Audit qualité et anomalies détectées
1. **Tétouan :** 0 horodatage dupliqué, 0 valeur manquante, 0 pas manquant, 0 séquence figée. Charge comprise entre `37 408 kW` et `133 130 kW` (médiane `69 981 kW`).
2. **Marrakech :** Présence de marqueurs `00:00:00` en fin de bloc journalier dans le CSV brut, correctement réordonnés par l'indexation temporelle et le rééchantillonnage `1h`. Charge horaire entre `356 kW` et `2 508 kW` (médiane `1 319 kW`), pointe diurne typique à **15 h** (climatisation en climat semi-aride).
3. **Laâyoune (Anomalie critique détectée et corrigée) :** L'audit des distributions a révélé **13 heures consécutives à `0.0 A`** (du `2023-01-28 22:00` au `2023-01-29 10:00`, coupure de télégestion). Dans le pipeline initial, ces zéros contaminaient `lag_24`, `lag_48` et `roll_24`, provoquant un effondrement de la généralisation sur l'essai (`+0.21 %` seulement). **Correction appliquée :** remplacement des valeurs `< 50 A` par `NaN` et interpolation temporelle avant le calcul de tous les retards.
4. **Météo ERA5 (Marrakech, Laâyoune, Fès) :** Températures, humidité relative et vitesse du vent horaires complètes sans valeurs manquantes.

---

## 4. Organisation de la Réalisation : WBS, RACI et Risques (Séance 4)

### 4.1 Découpage des travaux (WBS)
* **Lot 1 — Données & Audit :** Acquisition multi-sources, rééchantillonnage horaire, correction des coupures capteurs, calendrier marocain (fêtes nationales/religieuses 2017 et 2022–2024, Ramadan) et calcul des degrés-jours (`hdd = max(0, 15 - T)`, `cdd = max(0, T - 18)`).
* **Lot 2 — Ingénierie de variables & Modélisation :** Construction des retards stricts $\ge 24\ \text{h}$, inertie thermique, encodage cyclique horaire, entraînement des modèles de référence et ML.
* **Lot 3 — Validation & Robustesse :** Découpage chronologique Train / Validation / Essai, rééchantillonnage bootstrap (2 000 tirages), analyse de stabilité mensuelle et importance des variables.
* **Lot 4 — Extension Multi-Territoires :** Déploiement sur Marrakech, Laâyoune et transposition climatique sur Fès–Meknès.
* **Lot 5 — Plateforme Web & API :** Développement FastAPI (`api.py`), utilitaires partagés (`forecast_utils.py`, `multi_city_utils.py`) et interface interactive (`templates/dashboard.html`).

### 4.2 Matrice RACI

| Activité | Chef de Projet | Data Owner | Modélisateur | Validateur |
| :--- | :---: | :---: | :---: | :---: |
| Data scouting & Audit qualité | I | **A / R** | C | C |
| Pipeline anti-fuite & Nettoyage | I | C | **R** | **A** |
| Entraînement & Régularisation | I | I | **A / R** | C |
| Validation statistique & Bootstrap | C | I | C | **A / R** |
| API REST & Dashboard EcoGrid | **A** | I | **R** | C |
| Rapport d'ingénierie & Soutenance | **A / R** | C | C | C |

### 4.3 Registre des risques

| ID | Risque | Criticité | Mesure de maîtrise implémentée | État |
| :---: | :--- | :---: | :--- | :---: |
| **R1** | Fuite d'information future | Élevée | Retards $\ge 24\ \text{h}$ uniquement + découpage chronologique strict | **Maîtrisé** |
| **R2** | Rupture thermique estivale (plafonnement des arbres) | Élevée | Modélisation résiduelle (`ResidualModel`) sur $\Delta_t = Y_t - Y_{t-24}$ | **Résolu** |
| **R3** | Valeurs aberrantes capteurs (coupure Laâyoune) | Élevée | Filtrage `< 50 A` et interpolation avant calcul des retards | **Résolu** |
| **R4** | Surapprentissage sur séries saisonnières courtes | Moyenne | Régularisation XGBoost (`max_depth=3`, `subsample=0.8`, `min_child_weight=15`, `reg_lambda=5.0`) et `Ridge(alpha=10.0)` | **Résolu** |
| **R5** | Incertitude sur les facteurs d'émission | Moyenne | Restitution systématique en 3 scénarios sourcés (Ember / AIE) | **Maîtrisé** |

---

## 5. Appréciation des Moyens et Bénéfices : CAPEX / OPEX (Séance 5)

* **Investissements initiaux (CAPEX) :** **0 MAD** (utilisation de postes de travail étudiants et de jeux de données ouverts sous licence CC BY 4.0).
* **Charges d'exploitation (OPEX) :**
  * Temps d'ingénierie valorisé à un taux académique conventionnel de `100 MAD/h` sur 350 h (5 élèves $\times$ 70 h) = **35 000 MAD**.
  * Coût d'infrastructure et d'API externe = **0 MAD** (Open-Meteo gratuit sous CC BY 4.0, inférence locale en quelques millisecondes).
* **Bénéfices opérationnels :**
  * Réduction de l'erreur quadratique (RMSE) de **9,5 % à 42,6 %** sur les données réelles par rapport à la persistance 24 h.
  * Quantifications immédiates des économies potentielles d'écrêtement solaire diurne (15 % de réduction de pointe diurne) et de la sensibilité aux vagues de chaleur.

---

## 6. Protocole Expérimental, Modélisation et Résultats Certifiés (Séance 6)

### 6.1 Protocole anti-fuite et ingénierie des variables
Pour chaque heure $t$ d'un jour d'essai $J+1$, seules sont autorisées :
* **Variables calendaires :** `hour`, `dow`, `is_weekend`, `is_holiday`, `is_ramadan`, ainsi que l'encodage cyclique `sin_hour`, `cos_hour` (pour Tétouan).
* **Variables météorologiques et thermiques :** `temp`, `humidity`, `wind`, `hdd`, `cdd`, et pour Tétouan l'inertie thermique `temp_lag_24`, `temp_diff_24`, `temp_roll_24` et le rayonnement (`diffuse_general`, `diffuse`).
* **Variables autorégressives strictement décalées ($\ge 24\ \text{h}$) :** `lag_24`, `lag_48`, `lag_72`, `lag_168`, moyennes glissantes `roll_24`, `roll_168`, volatilité `roll_std_24`, et tendances `diff_24_48 = lag_24 - lag_48`, `diff_24_168 = lag_24 - lag_168`.

### 6.2 Résultats sur le territoire pilote : Tétouan (`train_tetouan.py`)
Découpage chronologique : **Entraînement** (`5 641 h`, janv.–août 2017) $\rightarrow$ **Validation** (`1 464 h`, sept.–oct. 2017) $\rightarrow$ **Essai** (`1 440 h`, nov.–déc. 2017).

| Modèle | MAE Essai (kW) | RMSE Essai (kW) | MAPE (%) | Gain RMSE vs Naïve | Temps Fit (s) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Référence Naïve (24 h)** | 2 076.1 | 3 188.2 | 3.33 % | — | 0.00 |
| **Forêt aléatoire** | 1 613.7 | 2 337.0 | 2.55 % | +26.7 % | ~1.5 |
| **Régression linéaire (Ridge)** | 1 581.4 | 2 095.0 | 2.57 % | +34.3 % | ~0.03 |
| **XGBoost (régularisé)** | 1 502.1 | 2 082.7 | 2.39 % | +34.7 % | ~0.4 |
| **HistGradientBoosting (Résiduel)** ⭐ *(retenu MAE val)* | **1 303.8** | **1 851.4** | **2.06 %** | **+41.9 %** | ~0.5 |
| **XGBoost sur écart à la veille** | **1 293.0** | **1 830.4** | **2.05 %** | **+42.6 %** | ~0.4 |

> **Progrès obtenu après réingénierie :** L'ajout des variables d'inertie (`diff_24_48`, `diff_24_168`, `temp_roll_24`) et la régularisation ont fait passer le RMSE d'essai de `2 037.4 kW` (+36.1 %) à **`1 830.4 kW` (+42.6 %)** avec XGBoost Résiduel et **`1 851.4 kW` (+41.9 %)** avec HistGradientBoosting Résiduel.

### 6.3 Synthèse Multi-Territoires (`train_multi_city.py` & `train_fes_transfer.py`)

| Territoire | Type de données | Découpage Train / Val / Essai | Modèle retenu (validation) | RMSE Essai | MAE Essai | MAPE | Gain RMSE vs Naïve |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **Tétouan** | Observé (SCADA kW) | 5 641 / 1 464 / 1 440 h | `HistGradientBoosting (Résiduel)` | **1 851.4 kW** | 1 303.8 kW | 2.06 % | **+41.9 %** |
| **Marrakech** | Observé (22 kV kW) | 5 447 / 1 464 / 1 656 h | `Régression linéaire (Ridge)` | **141.6 kW** | 115.3 kW | 9.12 % | **+20.4 %** |
| **Laâyoune** | Observé (22 kV A) | 5 287 / 1 464 / 1 824 h | `XGBoost` *(post-nettoyage)* | **27.5 A** | 21.0 A | 4.07 % | **+9.5 %** |
| **Fès–Meknès** | Simulé (ERA5 kW) | 5 641 / 1 464 / 1 464 h | `Régression linéaire` | **1 944.0 kW** | 1 495.8 kW | 2.05 % | **+70.6 %** |

### 6.4 Interprétabilité et variables dominantes
L'importance par permutation calculée sur Tétouan (`HistGradientBoosting (Résiduel)`) confirme que la dynamique est gouvernée par la charge de la veille et ses variations :
1. `lag_24` (**87.63 %**)
2. `dow` (**5.53 %**)
3. `diff_24_168` (**2.36 %**)
4. `diff_24_48` (**1.93 %**)
5. `cos_hour` (**1.61 %**) et `temp_roll_24` (**0.55 %**).

À Marrakech, la régression Ridge s'appuie principalement sur l'heure de la journée (pointe à 15 h liée à la climatisation) et `lag_24`, tandis qu'à Fès–Meknès l'amplitude thermique continentale rend `cdd` et `hdd` déterminants.

### 6.5 Bilan Carbone et incertitude du mix électrique
Sur la période d'essai de 60 jours à Tétouan (`92.8 GWh` observés vs `93.8 GWh` prévus, soit `+1.05 %` d'écart) :
* **Scénario Bas (`0.596 kgCO₂/kWh`, Ember 2024–2025) :** `55 295 tCO₂` observées vs `55 874 tCO₂` prévues.
* **Scénario Central (`0.658 kgCO₂/kWh`, AIE/Climatiq) :** `61 047 tCO₂` observées vs `61 686 tCO₂` prévues.
* **Scénario Haut (`0.720 kgCO₂/kWh`, AIE historique) :** `66 799 tCO₂` observées vs `67 499 tCO₂` prévues.

L'incertitude liée à la composition du mix électrique (**18,8 %** entre Bas et Haut) est **18 fois supérieure** à l'erreur prédictive du modèle (+1,05 %).

---

## 7. Architecture Complète de l'Application Web et de l'API

L'application **EcoGrid Maroc** repose sur une architecture modulaire découplant l'entraînement, la logique métier et l'interface utilisateur :

### 7.1 Modules Python
* **`api.py` (FastAPI) :**
  * `GET /` et `GET /dashboard` : Sert l'interface Web (`templates/dashboard.html`).
  * `GET /health` : État des 4 territoires, modèles chargés, RMSE de test, gains et distinction `is_simulated`.
  * `GET /forecast` : Prévision horaire 24 h avec intervalles à 90 %, observé, température, simulation thermique *What-If*, décomposition zonale (Tétouan Z1/Z2/Z3) et bilan $\text{CO}_2$.
  * `GET /api/overview` : Métriques comparatives de tous les modèles pour une ville.
  * `GET /api/monthly-stats` : Statistiques mensuelles et profils horaires semaine/week-end.
  * `GET /api/feature-importance` : Importance relative des variables (coefficients Ridge, `feature_importances_` XGBoost, ou `permutation_importance` pour les modèles résiduels).
  * `GET /api/morocco-cities` & `GET /api/presets` : Synthèse territoriale et scénarios types.
* **`forecast_utils.py` :** Contient `ResidualModel`, `compute_prediction_intervals`, `decompose_zones`, `calculate_emissions_summary` et `simulate_weather_anomaly` (avec sensibilités calibrées par territoire dans `THERMAL_SENSITIVITY`).
* **`multi_city_utils.py` :** Agrégation horaire des compteurs de Marrakech et Laâyoune et récupération/cache ERA5 Open-Meteo pour Fès.

### 7.2 Interface Web (`templates/dashboard.html`)
Conçue avec une barre latérale de navigation territoriale et 4 vues analytiques :
1. **Pilotage & Prévision J+1 :** KPIs dynamiques, graphique 24 h (prévision, observé, IC 90 %, courbe température superposable, sélecteur de zones Z1/Z2/Z3), **histogramme des résidus horaires** ($\text{Prévision} - \text{Observé}$), simulateur thermique $\Delta T \in [-5^\circ\text{C}, +5^\circ\text{C}]$, curseur d'intensité carbone, tableau 3 scénarios $\text{CO}_2$ et calculateur d'écrêtement solaire (15 %).
2. **Benchmark & Variables :** Graphique comparatif RMSE/MAE, tableau complet des métriques et graphique horizontal des variables explicatives dominantes.
3. **Stabilité & Saisonnalité :** Courbe mensuelle (moyenne, pointe, température) et comparaison des profils horaires semaine vs week-end.
4. **Multi-Villes & Soutenance :** Cartes comparatives en direct (Observé vs Simulé ERA5), synthèse du protocole anti-fuite et réponse structurée de soutenance.

---

## 8. Synthèse Critique, Limites et Réponse de Soutenance (Séance 7)

### 8.1 Limites identifiées
1. **Profondeur historique (1 an par ville) :** Ne permet pas de capter les tendances pluriannuelles (croissance démographique, électrification).
2. **Absence de données SCADA publiques pour Fès :** Impose une transposition simulée sur météo réelle ERA5, clairement signalée dans l'interface.
3. **Unité hétérogène à Laâyoune :** Mesures exprimées en Ampères (`A`) sans courbe de tension/facteur de puissance, interdisant une conversion directe en $\text{CO}_2$.

### 8.2 Réponse argumentée à la question de soutenance
> *« L’amélioration de précision justifie-t-elle la complexité supplémentaire du modèle ? »*

1. **Oui par rapport à une référence naïve :** Le passage à un modèle exploitant calendrier, météo et retards $\ge 24\ \text{h}$ réduit le RMSE de **+9,5 % à +42,6 %** sur données réelles.
2. **Non pour les arbres non linéaires en régime régulier :** À Marrakech, la régression linéaire Ridge (**+20,4 %**) surpasse XGBoost (**+18,0 %**) tout en étant 10 fois plus rapide et immédiatement interprétable.
3. **Oui pour `ResidualModel` face aux ruptures climatiques :** Lors des canicules estivales (juillet à Tétouan), les arbres standards plafonnent (`-13,5 MW` de biais). L'apprentissage de l'écart à la veille (`ResidualModel`) divise l'erreur estivale par deux et porte le gain hivernal à **+41,9 % – +42,6 %**, justifiant pleinement son intégration dans l'application.
