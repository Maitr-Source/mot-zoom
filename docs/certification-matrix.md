# Matrice de certification (phase 2)

Statut de chaque propriété au terme des phases 1 à 11 (2026-12-14).
Légende : **prouvé** = théorème Lean machine-vérifié ; **testé** = validation
empirique reproductible (pas une preuve) ; **argument** = raisonnement
papier relu ; **non couvert** = rien ne l'établit, à ne jamais présenter
comme vérifié. « Prouvé » porte toujours sur le modèle Lean
(`lean/Mots/*.lean`), jamais directement sur le code Python exécuté :
la correspondance d'implémentation est couverte par l'équivalence
d'algorithmes (`bestDP_eq_best`) + l'audit de code + les tests différentiels.

| Propriété | Statut | Preuve / évidence |
|---|---|---|
| Transitions : suppression d'exactement une lettre | prouvé + testé | `SupOp`, `isDel_iff` ; `tests/test_transitions.py`, oracle exhaustif |
| Interversion : deux positions distinctes, lettres distinctes (D3) | prouvé + testé | `IntOp`, `isSwp_iff` ; idem |
| Une seule opération par transition ; cible dans `D`, `|cible| ≥ m` | prouvé + testé | `Step`, `stepB_iff` ; oracle |
| Énumération des successeurs complète et exacte | prouvé (Lean) ; testé (Python) | `mem_successorsL_of_step`, `step_of_mem_successorsL` ; `par_interversion`/`par_suppression` vs oracle (dont 570 000 comparaisons exhaustives petit domaine) |
| Chemin admissible : tête = départ, sans répétition, queue hors visités | prouvé | `PathFrom`, `Reach.nodup`, `reach_iff_pathFrom` |
| Longueurs `≥ m` le long du chemin (queue) | prouvé | `Reach.length_ge` |
| Domaine `|start| ≥ m`, tous les mots `≥ m`, queue dans `D` (SpecPath) | prouvé sous hypothèse de domaine | `pathFrom_iff_specPath`, `optimal_spec` ; garde en CLI testée |
| Terminaison de l'algorithme de référence | prouvé | `best`/`bestDP` structurellement récursifs sur le carburant ; suffisance du carburant dans `optimal`/`best_dominates` |
| Optimalité : aucun chemin admissible ne bat le résultat (D4) | prouvé | `optimal`, `best_dominates` |
| Longueur maximale (pas seulement chemin maximal) | prouvé | `optimal_longest` |
| Départage D4 total et transitif (`Better` ordre strict total) | prouvé | `better_trichotomy`, `better_trans`, `better_asymm`, `ge_cons` |
| Unicité du résultat départagé | prouvé | `ge_antisymm`, `eq_best_of_dominates` |
| `bestDP` (DP à état réduit de `mots.py`) valide et optimale | prouvé | `bestDP_valid`, `bestDP_dominates`, `bestDP_optimal` |
| `bestDP = best` (même résultat, même carburant) | prouvé | `bestDP_eq_best` |
| Contrôleur d'admissibilité (`verifier`) sain | prouvé | `verifier_sound`, `chainOk_sound` |
| Variante stricte (`--strict`) au niveau modèle | prouvé sous `start ∈ D` | `optimal_strict` ; rejet CLI testé |
| Alphabet `Σ = a-z` : fermeture des chemins, ordre lex | prouvé sous entrées `Σ` | `Reach.sigmaWord`, `sigma_lex_iff` ; rejet/exclusion CLI testés |
| Correspondance `mots.py` (implémentation) ↔ `bestDP` (algorithme) | argument + testé exhaustivement | audit de code ligne à ligne (§5 du dossier) ; oracle sur petits univers exhaustifs (~570 000 cas), random seedé, vrai dictionnaire (`crosscheck_real_dict.py`, `scan_all_words.py`, `compare_lean.py`) — **aucune preuve machine sur CPython** |
| Normalisation Unicode `ν` (NFD, `Mn`, casse) | testé | `tests/test_normalisation.py` (+ CLI : accents, `œ` rejeté) ; version Unicode/Python épinglée au dossier |
| Chargeurs de dictionnaire (Python filtrant / Lean `a-z`) | testé | tests de chargement + CLI ; contrat figé §10.4–10.5 de la spécification |
| Dictionnaire réel `D_2` = 85 574 mots | testé (données) | SHA-256 revérifié ; reconstruction `tools/build_dictionnaire.py` (source non épinglée par hash) |
| Déterminisme des sorties | testé | tri partout + ordre total ; test CLI à `PYTHONHASHSEED` variable ; pas de théorème sur CPython |
| `--arbre` (énumération affichée, budgets) | testé | troncature signalée vérifiée en CLI ; sémantique figée §10.8, hors revendication d'optimalité |
| Terminaison Python sur le domaine | argument + testé | mesure lexicographique papier ; pile géante CLI + test chaîne 1 099 ; au-delà des ressources : échec bruyant, jamais de faux résultat |
| Complexité / temps de calcul | non couvert | mesures empiriques seulement ; aucune borne prouvée revendiquée |
| I/O de `mots_verifie` (fichier, arguments) | testé (CLI Lean via `compare_lean.py` + cas manuels) | moteur et revérification prouvés ; lecture/affichage dans la frontière de confiance |
| Contenu linguistique du dictionnaire (Lexique 3.83, seuil) | non couvert (éditorial) | choix D5 assumé ; la certification porte sur le problème `(D, m, start)`, pas sur la qualité du lexique |
| `sitegrab/`, `archive/mots_v1.py` | hors périmètre | exclus explicitement du domaine certifié (voir dossier §2) ; v1 conservée comme contre-exemple |
