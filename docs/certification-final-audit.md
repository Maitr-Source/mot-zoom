# Audit final de certification (Phase 11) — 2026-12-14

Re-vérification fraîche et indépendante des affirmations du dossier
(`docs/certification.md`), exécutée le 2026-12-14 après les Phases 1–10.
Chaque ligne ci-dessous a été réellement exécutée pendant cet audit
(builds séquentiels, jamais parallèles dans le même `.lake`).

## 1. Checklist exécutée

| # | Contrôle | Résultat frais |
|---|---|---|
| 1 | `lake build` (depuis `lean/`) | `Build completed successfully (18266 jobs)` — avertissements de linter seulement |
| 2 | `lake build mots_verifie` | `Build completed successfully (27382 jobs)` |
| 3 | `lake env lean Mots/Axioms.lean` | 23 théorèmes, chacun `[propext, Classical.choice, Quot.sound]` ; `sorryAx` = 0 occurrence, `Lean.ofReduceBool` = 0 occurrence |
| 4 | `lake env lean --run Mots/Reference.lean` | `abac > aabc > baac > baca` ; `chien > … > en` (7 mots) ; `abc > ab > a` |
| 5 | `python -B -m unittest discover -s tests` | `Ran 110 tests in 9.101s — OK` (dont exhaustif petit domaine et CLI) |
| 6 | `python -B tests/scan_all_words.py` | 85 574 départs, 0 inadmissible, 1,4 s, pire 1,8 ms (`acerbe`), 259 états (`partiels`), plus longue suite 18 mots (`amuserais`) |
| 7 | `python -B tests/crosscheck_real_dict.py` | longueurs 4–6 exhaustives + échantillons 7–8 : `ecarts=0`, `budgets epuises=0` |
| 8 | `python -B tools/compare_lean.py` | aucune divergence sur 18 mots (clôture Lean ↔ dictionnaire complet Python), y compris `amuserais` (18 mots) |
| 9 | Codes de sortie CLI (Phases 6–7, tests) | nominal 0 ; entrée invalide 2 (`--min 0`, départ hors `a-z`, dictionnaire absent) ; hors domaine signalé 0 ; échec de `verifier_suite` 3 — couverts par `tests/test_cli.py` |
| 10 | Fichiers intempestifs | aucun artefact de build suivi par git (`.gitignore`) ; sortie temporaire d'axiomes supprimée avant commit |

Échecs transitoires observés pendant les phases (verrous OneDrive sur
`.olean`) : sans objet pour le verdict — les builds finaux ci-dessus ont
réussi, et la CI rejoue les mêmes commandes hors OneDrive.

## 2. Findings ouverts (non bloquants pour le verdict ci-dessous)

1. **Aucune preuve machine de l'exécution CPython.** La fidélité de
   `mots.py` à `bestDP` repose sur l'audit de code et les tests exhaustifs
   petit domaine. C'est la limite structurelle du Niveau A renforcé ;
   elle est documentée (`docs/trust-boundary.md` §3), pas masquée.
2. **CI jamais exécutée sur un runner GitHub** à la date de cet audit :
   `.github/workflows/certification.yml` est écrit et localement équivalent
   aux commandes ci-dessus, mais son premier passage réel reste à observer
   après push. Actions à étiquettes flottantes et script elan depuis
   `master` : surface de confiance CI notée au dossier §5. Push tenté le
   2026-12-14 depuis l'environnement d'audit non interactif : refusé
   (`Permission denied (publickey)`, agent SSH absent) — le commit de
   certification est local et doit être poussé depuis un terminal doté des
   credentials (`git push origin main`).
3. **Aucune `LICENSE`** dans le dépôt (vérifié : absent). À ajouter par le
   propriétaire selon son choix.
4. **Version Unicode** : dossier figé sur CPython 3.10.11 / Unicode 13.0.0 ;
   la CI utilise CPython 3.12 (données Unicode plus récentes). Aucun impact
   observé sur `a-z`/`Mn`, mais la normalisation reste dépendante de
   l'interpréteur — surface de confiance assumée.
5. **Source du dictionnaire non épinglée par hash** :
   `tools/build_dictionnaire.py` télécharge Lexique sans contrôle d'intégrité
   de la source ; seul le produit `mots_fr.txt` est figé (SHA-256 au dossier).
6. **I/O de `mots_verifie` non prouvées** (lecture de fichier, arguments,
   affichage) : testées, avec revérification `verifier` à l'exécution.
7. **`--arbre` hors revendication d'optimalité** : énumération bornée
   (plafond 50, budget 200 000 nœuds), troncature signalée et testée.

## 3. Verdict

- **Algorithme : certifié.** La recherche exhaustive de référence (`best`)
  et la DP à état réduit de `mots.py` (`bestDP`) sont machine-prouvées
  correctes et optimales au sens D4, y compris l'équivalence
  `bestDP_eq_best`, le pont avec la spécification sous domaine
  (`optimal_spec`), la variante stricte au niveau modèle
  (`optimal_strict`), l'unicité (`eq_best_of_dominates`) et l'alphabet
  `a-z` sous entrées `Σ` (`Reach.sigmaWord`, `sigma_lex_iff`). Axiomes :
  les trois usuels uniquement, aucun `sorryAx`.
- **Implémentation Python : certifiée au sens Niveau A renforcé** — audit
  ligne à ligne contre `bestDP`, ~570 000 comparaisons exhaustives à un
  oracle indépendant sur le petit domaine, différentiel sur le vrai
  dictionnaire, contrat de codes de sortie testé de bout en bout. Ce n'est
  **pas** une preuve machine sur CPython.
- **`mots_verifie` : moteur prouvé, I/O en couche de confiance testée.**

En conséquence, la formulation honnête est : *« algorithme certifié ;
implémentations vérifiées par preuve du moteur + audit et tests
exhaustifs ; surfaces résiduelles documentées »*. Une revendication de
« certification complète » sans ces qualifications serait incorrecte.
