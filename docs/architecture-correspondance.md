# Phase 4 — Architecture de correspondance code exécuté ↔ modèle vérifié

## 1. Question

Le modèle Lean certifie deux algorithmes : `best` (référence exhaustive)
et `bestDP` (DP à état réduit de `mots.py`), avec `bestDP_eq_best`.
Mais `mots.py` exécuté par CPython n'est relié à ces preuves que par
audit de code et tests différentiels. Comment établir que le logiciel
réellement exécuté calcule la fonction prouvée ?

## 2. Options étudiées

### Option A — Vérification formelle directe de Python

Il faudrait une sémantique formelle de CPython (ou d'un sous-ensemble
fidèlement traduit) et prouver que `mots.py` la respecte.

- **Solidité :** faible en pratique. Aucun outil courant ne vérifie du
  code Python contre une sémantique complète de CPython ; les approches
  par traduction ajoutent la confiance dans le traducteur **et** dans
  l'interpréteur final, non prouvé.
- **Maintenance/performance/complexité :** effort de recherche,
  disproportionné ; performance inchangée mais non garantie.
- **Surface de confiance :** maximale (interpréteur entier).
- **Verdict : irréaliste** à effort raisonnable.

### Option B — Moteur certifié extrait de Lean, Python en interface

Le moteur de calcul est la fonction Lean prouvée, compilée en binaire
natif (`mots_verifie`). Python ne recalcule pas dans le chemin certifié :
il délègue au binaire, puis revérifie le résultat reçu.

- **Solidité :** maximale pour le calcul — le programme exécuté est
  littéralement `best`/`bestDP` compilé (`optimal`, `bestDP_optimal`) ;
  la correspondance moteur↔modèle est une identité, pas une preuve
  d'équivalence entre deux implémentations. Restent en confiance :
  compilateur/runtime Lean (Phase 8), couche d'I/O du binaire
  (contrats + tests, Phase 6), et la plomberie de délégation côté Python
  (revérifiée : admissibilité + égalité avec la DP Python, échec bruyant
  en cas de désaccord).
- **Maintenance :** une seule théorie de preuve ; `bestDP_eq_best`
  garantit que le chemin rapide Python et le moteur certifié décrivent
  le même algorithme.
- **Performance :** le binaire natif n'a pas la mémoïsation de la DP
  Python ; mesuré en §4. Le chargement d'un dictionnaire complet dans un
  `Finset` est quadratique (~12 min pour 85 574 mots) : le chemin
  certifié est donc un mode de référence, pas le mode rapide par défaut.
- **Complexité :** faible (un changement de moteur dans `Main.lean`,
  un mode de délégation dans `mots.py`).
- **Reproductibilité :** `lake build` épinglé (Lean 4.36.0, manifest),
  rejooué en CI.
- **Verdict : retenue.**

### Option C — Réimplémentation vérifiée en Dafny (ou équivalent)

Prouver une implémentation impérative en Dafny contre la même
spécification, puis l'exécuter.

- **Solidité :** bonne pour le code Dafny vérifié, mais la chaîne se
  brise ensuite : compilation Dafny vers un langage cible, puis —
  pour Python — exécution par CPython non prouvé. La correspondance
  « code réellement exécuté » n'est pas mieux établie qu'en option B.
- **Maintenance :** double système de preuve (Lean + Dafny) à maintenir
  en parallèle, pour des énoncés équivalents.
- **Complexité :** réécrire et prouver la DP à état réduit en Dafny est
  un effort comparable à la preuve Lean existante, en duplication.
- **Reproductibilité :** chaîne d'outils Dafny supplémentaire à épingler
  (absente de l'environnement actuel et de la CI).
- **Verdict : écartée** — coût double, garantie finale inférieure à B.

| Critère | A (preuve Python) | B (moteur Lean) | C (Dafny) |
|---|---|---|---|
| Solidité de la correspondance | faible | **identité programme/preuve** | interrompue au compilateur/interpréteur cible |
| Maintenance | mauvaise | **une preuve** | deux preuves |
| Performance | CPython (non garantie) | natif sans mémoïsation (mesuré §4) | selon cible |
| Complexité de mise en place | prohibitive | **faible** | élevée (double) |
| Surface de confiance | interpréteur complet | kernel+compilateur Lean, I/O testée | vérifieur+compilateur Dafny, runtime cible |
| Reproductibilité | faible | **lake build épinglé + CI** | à construire |

## 3. Architecture retenue (option B)

Deux chemins d'exécution, explicitement distingués :

1. **Chemin rapide (défaut, non certifié)** : `mots.py` DP Python.
   Étiqueté comme tel dans la documentation ; garanti par audit +
   tests exhaustifs petit domaine + `bestDP_eq_best` au niveau
   *algorithme* (pas au niveau exécution CPython).
2. **Chemin certifié** :
   - direct : `mots_verifie` (CLI native Lean) ;
   - via Python : `mots.py --certifie` délègue le calcul au binaire
     `mots_verifie` sur le **dictionnaire complet** (aucune clôture
     calculée en Python dans cette chaîne), récupère la suite affichée,
     la **revérifie** par `verifier_suite` sur le dictionnaire complet,
     et exige son **égalité** avec le résultat de la DP Python.
     Tout désaccord ou moteur absent → message clair et code 3 ou 2,
     **aucun résultat présenté comme certifié**. Propriété fail-safe :
     un bug de la DP Python peut bloquer le mode certifié (faux négatif
     bruyant) mais ne peut pas produire une sortie certifiée fausse
     (le moteur, lui, est prouvé).

Chaîne de correspondance du chemin certifié :
`bestDP_optimal`/`optimal` (modèle, ∀ dictionnaire) →
`bestDP_eq_best` (les deux moteurs Lean coïncident) →
`verifier_sound` (toute suite affichée par le binaire est admissible) →
revérification Python `verifier_suite` → égalité avec la DP.
La confiance résiduelle (compilateur, I/O, plomberie) est inventoriée
en Phase 8 (`docs/tcb.md`) ; elle est strictement plus petite que
« tout CPython ».

## 4. Choix du moteur Lean : mesure `best` vs `bestDP` natifs

`Main.lean` utilisait `best`. `bestDP` modélise la DP réelle de
`mots.py` ; les deux sont prouvés égaux (`bestDP_eq_best`), donc le
choix est uniquement une question de performance mesurée sur les
clôtures fournies (dictionnaire chargé, temps de recherche).

(Mesures remplies après expérience : voir le rapport de phase dans
`CERTIFICATION.md`.)

**Résultat de la mesure (2026-12-14, binaire natif, temps de recherche
affichés par l'exécutable) :**

| Clôture | `best` | `bestDP` |
|---|---|---|
| `chien` (13 mots) | 2 ms | 2 ms |
| `porte` (19 mots) | ~1–5 ms | 5 ms |
| `amuserais` (66 mots) | **4 598 ms** | 8 609 ms |

Résultats identiques dans les deux cas (conforme à `bestDP_eq_best`).
`bestDP` n'est pas plus rapide : sans mémoïsation, ses suppressions non
filtrées explorent davantage d'états que le filtrage par l'ensemble
complet des visités de `best` ; l'accélération de la DP Python vient de
sa mémoïsation, absente des deux fonctions Lean.

**Décision : le moteur de `mots_verifie` reste `best`** (satisfaction
directe de `best_valid`/`optimal`). `bestDP` conserve son rôle : miroir
prouvé de l'algorithme de `mots.py`, reliant la DP Python rapide — dont
la performance vient de la mémoïsation — à la sémantique certifiée.
