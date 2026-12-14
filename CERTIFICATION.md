# CERTIFICATION — mot-zoom (document central, mission 2026-12-14)

> Ce document est mis à jour à la fin de chaque phase. Chaque affirmation y
> renvoie à un théorème Lean, un résultat de compilation ou un test
> explicitement identifié. « Prouvé » = théorème machine-vérifié sur le
> modèle Lean ; « testé » = exécution vérifiée, sans valeur de preuve
> universelle. Voir aussi `docs/certification.md` (dossier de la mission
> précédente), `docs/certification-matrix.md`, `docs/trust-boundary.md`.

## État général (au 2026-12-14, après Phase 2)

- **Algorithme certifié au niveau modèle** : `Mots.optimal`,
  `Mots.bestDP_eq_best`, `Mots.optimal_spec` — 23 théorèmes contrôlés par
  `lean/Mots/Axioms.lean`, axiomes `[propext, Classical.choice, Quot.sound]`
  uniquement, aucun `sorryAx` (revérifié en Phase 1).
- **Implémentation Python** : audit de code + tests différentiels
  exhaustifs (petit domaine) ; **aucune preuve machine sur CPython**.
  La Phase 4 doit décider et établir l'architecture qui ferme cet écart.
- **Non certifiés à ce jour** : correspondance Python/Lean formelle,
  normalisation Unicode `ν` (testée), I/O de `mots_verifie` (testées,
  moteur prouvé), exécution CI sur GitHub (non observée depuis
  l'environnement d'audit), contenu linguistique du dictionnaire.

## Critères de certification finale (mission §4) — avancement

| Critère | État |
|---|---|
| Spécification mathématique complète | §10 figée (`docs/specification.md`) ; revue Phase 3 |
| Optimalité / correction / exhaustivité / terminaison démontrées | **prouvées** (modèle) |
| Équivalence de l'algorithme optimisé démontrée | **prouvée** (`bestDP_eq_best`) |
| Correspondance implémentation ↔ spécification établie | testée/auditée ; **à établir en Phase 4** |
| Normalisation des données vérifiée | testée ; formalisation Phase 5 |
| Interfaces et conversions vérifiées | contrat + tests CLI ; anomalies A/B corrigées en Phase 2 |
| Intégrité du dictionnaire documentée | SHA-256 figé et revérifié ; source non épinglée (Phase 5) |
| Absence d'hypothèses cachées | énoncés centraux relus en Phase 1 ; revue Phase 3 |
| Trusted Computing Base documentée | `docs/trust-boundary.md` ; inventaire Phase 8 |
| Compilation reproductible | pipeline CI écrit ; exécution GitHub à prouver (Phase 9) |
| Tests de non-régression réussis | 115 tests OK après Phase 2 |
| Audit contradictoire terminé | Phase 10 |
| Aucune anomalie critique connue | A/B corrigées ; réaudit continu |

---

## Phase 1 — Audit et état de référence

- **Objectif :** auditer le dépôt avant toute modification ; reproduire les
  résultats annoncés ; vérifier les lacunes et les anomalies A/B.
  Rapport complet : `docs/audit-mission2-phase1.md`.
- **État initial :** `HEAD = origin/main = 789f9b6`, arbre propre ;
  CPython 3.10.11 local / 3.12 CI ; Lean 4.36.0, Mathlib `fc4f59e…` épinglée.
- **Travaux :** inventaire (61 fichiers suivis) ; recherche exhaustive
  `sorry|unsafe|native_decide|ofReduceBool|axiom|extern` dans
  `lean/**/*.lean` → aucune occurrence de code ; lecture des énoncés de
  `optimal`, `bestDP_eq_best`, `optimal_spec`, `optimal_strict`,
  `verifier_sound` (hypothèses explicites, aucune cachée relevée) ;
  reproduction build/axiomes/tests/scan/crosscheck/exécutable Lean.
- **Fichiers modifiés :** aucun (hors le rapport `docs/audit-mission2-phase1.md`).
  **Théorèmes modifiés :** aucun.
- **Résultats réels :** `lake build` OK (18266 jobs) ; 23 théorèmes,
  3 axiomes usuels ; `Ran 110 tests — OK` ; scan 85 574/0 anomalie ;
  SHA-256 de `mots_fr.txt` revérifié.
- **Anomalies confirmées :**
  - **A** : `python mots.py` sans argument → aide + code **0** (exigé : 2).
  - **B** : fichier absent/répertoire → code 2 ✔, mais `charger_dictionnaire`
    (`mots.py:182`) ouvrait sans garde → `PermissionError`/TOCTOU en traceback.
- **Décision :** validée par l'utilisateur (« procéder à la Phase 2 »).

## Phase 2 — Correction des anomalies existantes

- **Objectif :** corriger A et B, auditer les autres divergences
  d'interface, ajouter des tests de régression.
- **État initial :** cf. Phase 1 §5 (preuves par exécution des codes de sortie).
- **Travaux réalisés :**
  - **A** (`mots.py`, `main`) : argument manquant → aide sur stderr puis
    `_sortir_entree_invalide` → **code 2** (contrat §10.10).
  - **B** (`mots.py`, `charger_dictionnaire`) : ouverture/lecture enveloppées
    dans `try/except OSError` → message « Dictionnaire illisible : … » et
    **code 2** ; couvre fichier absent au moment de l'ouverture, permission
    refusée, répertoire, erreur de lecture. `errors="replace"` conservé et
    documenté (octets indécodables remplacés puis filtrés par le test `a-z`).
  - **Autres divergences vérifiées** (aucune correction requise) :
    `--min abc` → argparse code 2 ; `--help` → code 0 (convention standard,
    conservée) ; mot vide `""` → code 2 ; `--min 0`, `--plafond < 0`,
    dictionnaire vide → code 2 explicites ; côté Lean, `--dico` sans valeur
    → code 2 (déjà conforme, revérifié en Phase 1).
- **Fichiers modifiés :** `mots.py` (correctifs A/B),
  `tests/test_cli.py` (+5 tests de régression), `README.md`,
  `docs/certification.md`, `docs/trust-boundary.md` (compteur 110 → 115 tests),
  `docs/audit-mission2-phase1.md` (rapport Phase 1), ce fichier.
  **Théorèmes modifiés :** aucun.
- **Hypothèses utilisées :** contrat de codes de sortie figé
  (`docs/specification.md` §10.10 : 0 succès/hors-domaine signalé,
  2 entrée invalide, 3 échec de contrôle interne).
- **Commandes et résultats réels :**
  - Probes manuelles : aucun argument → 2 ; `--dico` absent → 2 ;
    mot vide → 2 ; `--min abc` → 2 ; `--help` → 0.
  - `python -B -m unittest discover -s tests` → **`Ran 115 tests — OK`**
    (110 + `test_argument_manquant_code2`, `test_mot_vide_code2`,
    `test_dico_repertoire_code2`, `test_dico_vide_code2`,
    `test_chargeur_illisible_code2` — ce dernier exerce la branche
    `except OSError` via un chemin absent, même branche que
    `PermissionError`).
  - `scan_all_words.py` / `crosscheck_real_dict.py` : inchangés, OK.
- **Anomalies détectées :** A et B corrigées et verrouillées par tests.
  Limite connue : aucun test ne supprime réellement les permissions de
  lecture d'un fichier sous Windows (ACL) ; la branche `OSError` est couverte
  via `FileNotFoundError`, et `PermissionError` est la même branche de code.
- **Risques résiduels :** `charger_dictionnaire` termine désormais le
  processus (code 2) sur erreur d'E/S — cohérent avec `trouver_dico` ;
  les appelants internes (`tools/`, tests) utilisent des chemins valides.
- **Décision :** Phase 2 terminée ; en attente de validation pour la Phase 3.
