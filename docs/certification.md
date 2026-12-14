# Dossier de certification — mots.py / chaîne Lean

> Date de clôture : 2026-12-14. Ce dossier rassemble le périmètre, les
> preuves, les tests et les surfaces de confiance au moment de la revue
> finale (`docs/certification-final-audit.md`). Il ne remplace pas
> `docs/trust-boundary.md`, qui reste le document de référence sur ce qui
> est prouvé / testé / supposé.

## 1. Périmètre certifié

| Composant | Statut revendiqué |
|---|---|
| Modèle Lean (`lean/Mots/*.lean`) : `Step`, `PathFrom`, ordre D4, `best` | **prouvé** |
| Algorithme de la DP Python (`bestDP`, état réduit) | **prouvé égal à `best`** (`bestDP_eq_best`) |
| Pont spécification : domaine, `--strict` (modèle), unicité, alphabet `Σ` | **prouvé sous hypothèses explicites** (`Mots/Spec.lean`) |
| `mots.py` (implémentation CPython) | **audit de code + tests exhaustifs petit domaine + différentiel vrai dictionnaire** ; aucune preuve machine sur CPython (Niveau A renforcé) |
| `mots_verifie` (binaire natif Lean) | moteur `best` **prouvé** ; I/O, arguments, affichage : couche de confiance **testée** |
| `--arbre` | affichage énumératif borné, troncature signalée ; **hors** revendication d'optimalité |
| Dictionnaire `D_2 = mots_fr.txt` | donnée figée par SHA-256 ; contenu linguistique **non prouvé** |

Hors périmètre : `sitegrab/` (autre projet, dépendances tierces), `archive/`
(versions historiques, dont `mots_v1.py` réfuté), les outils de construction
du dictionnaire au-delà de la reconstruction reproductible documentée.

## 2. Spécification figée

`docs/specification.md` §10 (v2, 2026-12-14) : D4 = longueur maximale, puis
mot final le plus court, puis plus petit tuple lexicographique ; domaine
`m ≥ 1`, `D ⊆ Σ*` fini, tous les mots de `D` de longueur `≥ m`,
`|start| ≥ m`, `Σ = {a..z}`. Hors domaine : aucune revendication, sorties
prévues par le contrat de codes de sortie (0 = succès ou hors-domaine
signalé, 2 = entrée invalide, 3 = échec de contrôle interne).

## 3. Preuves Lean (57 contrôles directs d'axiomes : 55 dans `Mots/Axioms.lean` + 2 dans `Main.lean` ; sortie archivée dans `docs/audit-axiomes-sortie.txt`)

Axiomes : uniquement `[propext, Classical.choice, Quot.sound]` ; aucun
`sorryAx`, aucun `Lean.ofReduceBool` (`decide` n'est utilisé que sur les
petits exemples de référence). Inventaire principal :

- `stepB_iff`, `reach_iff_pathFrom`, `Reach.nodup`, `Reach.length_ge` ;
- `best_valid`, `best_dominates`, `optimal`, `optimal_longest` ;
- `bestDP_valid`, `bestDP_dominates`, `bestDP_optimal`, `bestDP_eq_best`
  (miroir Lean de la DP Python : échanges dans les successeurs visités déjà
  vus, suppressions réinitialisant les visités à `{v}`, invariant `SegInv`) ;
- `pathFrom_iff_specPath`, `optimal_spec`, `optimal_strict`,
  `eq_best_of_dominates` (unicité) ;
- `Reach.sigmaWord`, `sigma_lex_iff` (alphabet `a-z`) ;
- `verifier_sound`, `chainOk_sound`.

## 4. Correspondance Python ↔ algorithme prouvé

Audit ligne à ligne de `Jeu` dans `mots.py` contre `bestDP` :

- génération des successeurs par classes d'anagrammes (interversions) et par
  suppressions, filtrés par `D` et `|·| ≥ m` ;
- état `(mot, visités ∩ classe)` ; suppression ⇒ visités réinitialisés ;
- repli par l'ordre D4 (longueur, mot final, tuple) ;
- compteur `partiels` (diagnostic), aucun budget dans le calcul.

Garantie apportée : tests différentiels exhaustifs contre un oracle
indépendant (`tests/reference_oracle.py`) sur tout le petit domaine borné
(`tests/test_exhaustive_small.py` : ~570 000 comparaisons, 0 divergence),
validation croisée sur le vrai dictionnaire (`crosscheck_real_dict.py` :
écarts = 0, budgets épuisés = 0), balayage d'admissibilité des 85 574 départs
(`scan_all_words.py` : 0 anomalie). Limite assumée : ce sont des tests,
pas une preuve d'équivalence pour toutes les entrées (voir
`docs/trust-boundary.md` §3).

## 5. Audit des dépendances (Phase 8)

Inventaire TCB complet et argumenté : `docs/tcb.md` (Phase 8). Synthèse :

| Élément | Version / épingle |
|---|---|
| Python local | 3.10.11, Unicode 13.0.0 (`unicodedata`) |
| Python CI | 3.12 (voir `.github/workflows/certification.yml`) — version Unicode différente : la normalisation des caractères concernés (`a-z`, marques `Mn`) est stable entre ces versions, mais le dossier fige 3.10.11/13.0.0 comme référence locale |
| Dépendances Python du périmètre certifié | **aucune** : bibliothèque standard uniquement (`sys`, `argparse`, `threading`, `unicodedata`, `pathlib`, `itertools`, `unittest`, `subprocess`, `tempfile`, `collections`) |
| Lean | 4.36.0 (`leanprover/lean4:v4.36.0`, commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`) |
| Mathlib | rev `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` (`v4.36.0`), épinglée dans `lean/lake-manifest.json` ; dépendances transitives épinglées par révision dans le même manifeste |
| Actions CI | `actions/checkout@11bd7190…` (v4.2.2), `actions/setup-python@0b93645e…` (v5.3.0) épinglées par SHA ; runner `ubuntu-24.04` ; Python `3.12.7` ; script elan épinglé par révision `a39a93da…` + SHA-256 vérifié (Phase 9 — cf. `docs/tcb.md` §2.8 pour le run n°1 diagnostiqué) |
| Téléchargement | `tools/build_dictionnaire.py` lit Lexique via `urllib` sans épinglage par hash de la source ; le produit est figé par SHA-256 (ci-dessous) |
| Dictionnaire `D_2` | SHA-256 `910e5e381b81ea272286a0c7c9101e48dcfa85190ac1ff308397f00231b77beb`, 85 574 mots uniques triés `a-z`, longueurs 2–21, plus grande classe d'anagrammes 9 |
| `sitegrab/` | hors périmètre ; dépendances propres (`click`, `rich`, `httpx`) non auditées ici |
| Licence | **absente** du dépôt au 2026-12-14 (`LICENSE` introuvable) — point ouvert, cf. audit final |

## 6. Reproduction

```powershell
# Python (depuis la racine du dépôt)
python -B -m unittest discover -s tests        # 186 tests
python -B tests/scan_all_words.py              # 85 574 départs, admissibilité
python -B tests/crosscheck_real_dict.py        # DP vs force brute, vrai dico
python -B tools/compare_lean.py                # Python vs binaire Lean natif

# Lean (depuis lean/) — builds séquentiels, ne pas paralléliser dans le même .lake
lake exe cache get                             # Mathlib précompilée
lake build                                     # LIB_OK
lake build mots_verifie                        # EXE_OK
lake env lean Mots/Axioms.lean                 # 55 contrôles, axiomes usuels (sortie historique : docs/audit-axiomes-sortie.txt)
lake env lean --run Mots/Reference.lean        # 3 exemples (aussi prouvés par decide)
```

## 7. Surfaces de confiance résiduelles

1. Fidélité du code Python/`mots_verifie` (I/O) à l'algorithme prouvé :
   audit + tests, pas de preuve machine — **le point principal**.
2. Normalisation Unicode `ν` (version de données Unicode de l'interpréteur).
3. Contenu et provenance linguistiques de `mots_fr.txt`.
4. Chaîne de fabrication : CPython, compilateur/runtime Lean, CI
   (épinglage SHA/version/révision fermé en Phase 9 ; cache Mathlib
   conservé, décision documentée) — détail dans `docs/tcb.md` §2.8.
5. Ressources : terminaison prouvée au niveau modèle ; la récursion Python
   est bornée (20 000 cadres, pile géante jusqu'à 128 Mio) et échoue
   bruyamment au-delà — jamais de faux résultat silencieux.

## 8. Verdict

Voir `docs/certification-final-audit.md` : **algorithme certifié
complètement au niveau modèle (référence + DP) ; implémentations certifiées
au sens Niveau A renforcé (Python) et moteur prouvé + I/O testée
(`mots_verifie`).** Aucune revendication de preuve machine de l'exécution
CPython.
