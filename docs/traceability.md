# Matrice de traçabilité — spécification §10 ↔ preuves ↔ tests

> Établie le 2026-12-14 (Phase 0 du plan de certification de bout en
> bout). « Prouvé » = théorème Lean (`lean/Mots/*.lean`, contrôles
> d'axiomes dans `lean/Mots/Axioms.lean` + `lean/Main.lean`) ;
> « testé » = exécution vérifiée, sans valeur de preuve. La validation
> humaine du document source reste en attente (voir §2).

## 1. Traçabilité par point de la spécification

| §10 | Exigence | Preuve Lean | Test / autre |
|---|---|---|---|
| 1 D4 figé | longueur max, final le plus court, plus petit tuple | `Better`/`Ge`/`pick`, `ge_cons`, `better_trichotomy`, `sigma_lex_iff` | contre-exemple D4 épinglé (`tests/test_paths.py`), oracle `reference_oracle` |
| 2 Domaine certifié | `m ≥ 1`, `D ⊆ Σ*` fini, `|s| ≥ m` ; hors domaine sans suite revendiquée | `optimal_spec` (sous `|s| ≥ m`), `best_short_start*`, `pathFrom_short_start_eq`, `best_empty_dict` | précédence hors-domaine-avant-chargement (`test_cli`, `test_lean_cli`) |
| 3 Alphabet/fermetures | `Σ = {a..z}`, ordre des points de code | `Reach.sigmaWord`, `sigmaWord_tail`, `isSigmaWordB_eq_true`, `sigma_lex_iff` | `test_normalisation` |
| 4 Normalisation | `ν` partielle ; échecs → code 2 (départ) / exclusion (lignes) | contrat *post*-normalisation : `parseDict`, `mem_parseDict`, `parseDict_subset_sigma`, `parseDict_length_ge`, `optimal_spec_sigma` | `ν` elle-même **testée** (`test_normalisation`, garde de version Unicode) ; chargeurs (`test_lean_cli`, divergence UTF-8 Phase 10 épinglée) |
| 5 Dictionnaire réel | `D_2` figé par SHA-256, format | — (donnée externe) | `test_dictionnaire_reel` (hash, tri, unicité, format) ; provenance Lexique **épinglée** (hash source `637ba37a…e52b`, reconstruction bit-identique vérifiée le 2026-12-15 ; `test_build_dictionnaire`) |
| 6 `--strict` | `s ∈ D` exigé (code 2 sinon) | `optimal_strict` | CLI des deux moteurs |
| 7 Unicité | résultat unique | `eq_best_of_dominates` | déterminisme multi-graines (`test_cli`) |
| 8 `--arbre` | affichage borné, troncature signalée, **non certifié** | — (hors revendication) | `test_cli` (budget/plafond) |
| 9 Ressources | terminaison ; échec bruyant hors contraintes | terminaison de `best`/`bestDP` par carburant (`optimal`/`bestDP_optimal`) ; aucune borne de complexité | pile géante testée (chaîne 1 099), budget moteur clôture (`test_moteur_budget`) |
| 10 Contrat d'interface | codes 0/2/3, précédence des validations | partiel : prédicat Σ (`isSigmaWord_eq_isSigmaWordB`) ; parsing/IO restants (Phase 2) | `docs/interfaces-rapport.md`, `test_cli`, `test_lean_cli` |
| 11 `--certifie` | délégation au moteur prouvé, revérification, égalité DP, fail-safe | `optimal` + `verifier_sound` + **`verifier_complete`/`verifier_best_canonical`** (code 3 prouvé mort au carburant canonique) | `test_cli.TestCliCertifie`, batterie adversariale Phase 10 |
| 12 Authentification | `--dico-sha256` / `--moteur-sha256`, parseur strict | — (mécanisme Python testé ; pas de preuve sur CPython) | `test_sha_options`, `test_release_gate` (`tools/release_manifest.py`) |

Couches de preuve du moteur, pour mémoire : `stepB_iff`,
`reach_iff_pathFrom`, `Reach.nodup`, `best_valid`, `best_dominates`,
`optimal`, `optimal_longest`, `bestDP_valid`, `bestDP_dominates`,
`bestDP_eq_best`, `chainOk_sound`, `chainOk_complete`,
`step_length_le`, cas limites (`best_short_start_canonical`, …) —
57 contrôles directs d'axiomes (55 dans `Mots/Axioms.lean` + 2 dans
`Main.lean`), porte `tools/check_axioms.py`.

## 2. Configurations certifiées (proposition — validation humaine en attente)

| Configuration | Affirmation revendiquée | TCB résiduelle propre |
|---|---|---|
| `mots_verifie` direct | suite optimale du modèle (moteur prouvé, `verifier` avant affichage) | compilateur/runtime Lean, IO testée (Phase 2 restante), OS/matériel, interprétation humaine de la spec |
| `mots.py --certifie` (sans épinglage) | délégation fail-safe : aucun faux « certifié » | + CPython (plomberie), identité du binaire **non authentifiée** |
| `mots.py --certifie --moteur-sha256 HEX --dico-sha256 HASH` | idem + binaire et dictionnaire authentifiés avant usage | + SHA-256 (stdlib), parseur strict testé |
| `mots.py` défaut | **aucune** (chemin rapide étiqueté non certifié) | tout CPython + le code Python |

La validation humaine de la spécification (§10), la signature de
release et l'observation du run CI post-push sont des actions
utilisateur explicites du plan (Phase 0) — non réalisables par la
session d'exécution, qui ne dispose d'aucune clé.
