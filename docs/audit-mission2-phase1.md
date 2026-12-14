# Mission 2 — Phase 1 : audit et état de référence (2026-12-14)

> **Objectif :** auditer le dépôt actuel avant toute modification, reproduire
> les résultats annoncés, vérifier les lacunes et les deux anomalies
> signalées (A : argument manquant ; B : dictionnaire illisible).
> **Aucun fichier du projet n'a été modifié pendant cette phase** (seul ce
> rapport a été créé). Décision en attente de validation avant Phase 2.

## 1. État initial (vérifié)

- Dépôt propre, `HEAD = 789f9b6` = `origin/main` (le push de la mission
  précédente a donc eu lieu ; l'exécution réelle de la CI sur GitHub
  n'est pas vérifiable depuis cet environnement — pas de CLI `gh`).
- 61 fichiers suivis. Périmètre certifié : `mots.py`, `lean/Mots/*.lean`,
  `lean/Main.lean`, `tests/`, `tools/`, `docs/` ; hors périmètre :
  `sitegrab/` (autre projet), `archive/` (historique).
- Outils : CPython 3.10.11 (Unicode 13.0.0) en local, 3.12 en CI ;
  Lean 4.36.0 (commit `611c117…`), Mathlib `v4.36.0` rev `fc4f59e…`
  épinglée dans `lean/lake-manifest.json`.
- `mots_fr.txt` SHA-256 revérifié :
  `910E5E38…B77BEB` (85 574 mots). Aucune `LICENSE`. Pas de
  `CERTIFICATION.md` à la racine (le dossier existant est
  `docs/certification.md`).

## 2. Surface non vérifiée recherchée (Lean)

Recherche exhaustive sur `lean/**/*.lean` :
`sorry|admit|unsafe|native_decide|ofReduceBool|axiom|extern|implemented_by`
→ **aucune occurrence de code** (3 mentions en commentaires/docstring
uniquement). 75 théorèmes dans les modules. Les `decide` de
`Mots/Reference.lean` ne portent que sur 3 petits exemples fermés
(aucun `Lean.ofReduceBool`).

Hypothèses des théorèmes centraux (lecture des énoncés) :

| Théorème | Hypothèses |
|---|---|
| `Mots.optimal` (`Search.lean:186`) | aucune — ∀ `D m start`, carburant `\|insert start D\| - 1` interne |
| `Mots.bestDP_optimal`, `Mots.bestDP_eq_best` (`DP.lean:256,279`) | aucune — même carburant |
| `Mots.optimal_spec` (`Spec.lean:68`) | `m ≤ \|start\|` uniquement |
| `Mots.optimal_strict` (`Spec.lean:79`) | `m ≤ \|start\|`, `start ∈ D` |
| `Mots.best_valid`/`best_dominates` (internes) | `D ⊆ S`, `vis ⊆ S`, `w ∈ S`, `w ∈ vis` — hypothèses d'invariant dischargeées par `optimal` |
| `Mots.verifier_sound` | aucune sur l'entrée (son est inconditionnel) |

Aucune hypothèse cachée relevée dans les énoncés centraux : les
restrictions (domaine, `Σ`) sont explicites et nommées.

## 3. Reproduction des résultats (2026-12-14, cette session)

| Commande | Résultat réel |
|---|---|
| `lake build` (`lean/`) | `Build completed successfully (18266 jobs)` |
| `lake env lean Mots/Axioms.lean` | 23 lignes, toutes `[propext, Classical.choice, Quot.sound]` ; `sorryAx`/`ofReduceBool` : 0 |
| `python -B -m unittest discover -s tests` | `Ran 110 tests in 8.926s — OK` |
| `python -B tests/scan_all_words.py` | 85 574 départs, 0 inadmissible |
| `python -B tests/crosscheck_real_dict.py` | aucune divergence, budgets épuisés = 0 |
| `mots_verifie.exe chien --dico clotures\chien.txt` | chaîne optimale 7 mots, code 0 |
| `mots_verifie.exe chien --dico` (sans valeur) | erreur explicite, code 2 |

## 4. Statut par propriété

| Propriété | Statut |
|---|---|
| Transitions, admissibilité, absence de répétition | **prouvée** (`stepB_iff`, `Reach.nodup`, `Reach.length_ge`) + testée |
| Optimalité D4 + longueur maximale de `best` | **prouvée** (`optimal`, `optimal_longest`) + testée vs oracle |
| Équivalence DP/`best` (`bestDP_eq_best`) | **prouvée** au niveau algorithme ; **testée** pour le code Python |
| Unicité du résultat départagé | **prouvée** (`eq_best_of_dominates`) |
| Domaine `\|start\| ≥ m`, variante stricte (modèle), alphabet `Σ` | **prouvées sous hypothèses explicites** (`Spec.lean`) |
| Terminaison | **prouvée** pour `best`/`bestDP` (carburant) ; argument + test pour la récursion Python |
| Fidélité `mots.py` ↔ `bestDP` | **auditée + testée exhaustivement** (petit domaine) ; **non prouvée** sur CPython |
| I/O de `mots_verifie` (fichier, args, affichage) | **testées** ; moteur et `verifier` prouvés |
| Normalisation Unicode `ν` | **testée** ; **non formalisée** |
| Contenu de `mots_fr.txt` | SHA-256 vérifié (**intégrité**) ; provenance linguistique **supposée** (source non épinglée par hash) |
| CI GitHub | workflow présent et localement équivalent ; **non vérifiée sur runner** |
| Dépendances Python du périmètre | **vérifiées** : stdlib uniquement |
| `LICENSE` | **absente** (non vérifié / non traité) |

## 5. Anomalies A et B — vérification sur la version actuelle

### Anomalie A (argument manquant) : **CONFIRMÉE, toujours présente**

`python mots.py` (aucun argument) affiche l'aide et sort avec le **code 0**
(reproduit cette session). Cause : `mots.py:438` (`nargs="?"`) et
`mots.py:452-456` (`print_help()` puis `return` → 0). Le contrat figé
(spécification §10) exige le code **2** pour une entrée invalide.
Correctif proposé (Phase 2) : sortir via `_sortir_entree_invalide`
(code 2), aide éventuellement conservée sur stderr ; test de régression CLI.

### Anomalie B (dictionnaire illisible) : **PARTIELLEMENT couverte**

- Fichier absent (`--dico inexistant.txt`) → « Dictionnaire introuvable »,
  code 2 ✔ (`trouver_dico`, `mots.py:161-162`).
- Chemin existant mais non-fichier (répertoire) → même rejet code 2 ✔
  (reproduit : `--dico tests`).
- **Reste non contrôlé** : `charger_dictionnaire` (`mots.py:182`) appelle
  `open()` **sans garde** — une `PermissionError` (fichier présent mais
  illisible), une erreur de lecture en cours de lecture, ou une disparition
  du fichier entre le test `is_file()` et l'ouverture (TOCTOU) produiraient
  un traceback non contrôlé (code 1), hors contrat. De plus,
  `errors="replace"` substitue silencieusement les octets indécodables
  (choix à documenter/assumer).
- Correctif proposé (Phase 2) : envelopper l'ouverture/lecture dans un
  `try/except OSError` → `_sortir_entree_invalide` (code 2) ; tests de
  régression (fichier absent déjà couvert ; permission/illisible via
  répertoire-déjà-couvert + cas simulé si possible sous Windows).

### Autres divergences interface ↔ spécification relevées

- `--min abc`, argument inconnu, `--dico` sans valeur : argparse → code 2 ✔
  (conforme). `--min 0` / `--plafond < 0` : code 2 explicite ✔.
- Côté Lean : `--dico` sans valeur, `--min 0`, départ hors `a-z`,
  dictionnaire illisible → code 2 (reproduit sur `--dico` nu) ✔.

## 6. Lacunes à traiter (Phases 2–10)

1. **A/B ci-dessus** (Phase 2) — seuls défauts de code confirmés à ce jour.
2. Correspondance Python/Lean : architecture à décider en Phase 4
   (moteur Lean comme référence exécutable + Python en interface verrouillée,
   ou maintien Niveau A renforcé assumé). Critère impératif de la mission :
   la correspondance doit être établie, pas seulement testée.
3. Normalisation Unicode : formalisation au moins de la partie `a-z`/
   rejet (partiellement faite via `SigmaWord`) ; `ν` reste testée.
4. CI : `origin/main` à jour mais exécution GitHub **non vérifiée** depuis
   cet environnement (pas de `gh`) ; §Phase 9 devra la prouver ou la marquer.
5. `LICENSE` absente ; épinglage CI (actions flottantes, script elan
   `master`) ; source Lexique non épinglée par hash.
6. `CERTIFICATION.md` racine demandé par la mission : à créer en Phase 2
   (document central mis à jour à chaque phase), l'existant étant
   `docs/certification.md`.

## 7. Commandes exécutées (cette phase)

Git : `status`, `log`, `ls-files`, `status -sb` — arbre propre,
`main = origin/main = 789f9b6`. Versions : `python --version`, `lean --version`.
Recherches : `sorry|unsafe|native_decide|…` (Lean), énoncés des théorèmes centraux.
Probes CLI : aucun argument, `--dico` absent/répertoire, binaire Lean nominal
et `--dico` nu. Reproduction : builds, axiomes, tests, scan, crosscheck (§3).

## 8. Tests réussis / échoués

Réussis : tout ce qui est listé au §3. Échoués : aucun (les deux anomalies
A/B sont des défauts de contrat reproduits au §5, pas des échecs de tests —
la suite actuelle ne les couvre pas : le cas « aucun argument » n'est pas
testé en CLI, et aucun test ne simule un fichier présent mais illisible).

## 9. Risques résiduels

CPython non prouvé (structurel, Phase 4) ; I/O Lean en couche de confiance ;
verrous OneDrive transitoires sur `.olean` (builds séquentiels) ; CI non
observée ; Unicode dépendant de l'interpréteur (3.10.11 local vs 3.12 CI).

## 10. Décision

**Phase 1 terminée, aucun fichier modifié** (hors ce rapport). Les acquis
Lean annoncés sont tous reproduits ; les anomalies A (confirmée) et B
(partielle) sont localisées précisément. En attente de validation pour
entreprendre la **Phase 2** (correctifs A/B + tests de régression + autres
divergences d'interface relevées au §5, création de `CERTIFICATION.md`).
