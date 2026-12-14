# Preuves formelles (Lean 4)

Ce dossier contient une **formalisation machine-vérifiée** du jeu de mots :
modèle des opérations, spécification des suites admissibles, ordre de départage
D4, algorithme de recherche et **preuve d'optimalité**. Aucun `sorry`, aucun
axiome ajouté.

> **Portée exacte.** La preuve porte sur le modèle formel décrit ici, **pas sur
> `mots.py`**. Elle établit que l'algorithme de référence est correct et
> optimal pour un dictionnaire fini quelconque. C'est le **Niveau A** du plan
> (`plan_verification_formelle_mots.md`) : la référence Lean est certifiée, et
> Python est comparé à cette référence par des tests. Le **Niveau B**
> (génération de code exécutable depuis Lean) est réalisé **partiellement** :
> `mots_verifie` exécute le moteur prouvé `Mots.best` compilé en natif, mais
> son I/O et son interface restent hors preuve — et la suite affichée est
> revérifiée à l'exécution par `Mots.verifier` (prouvé par `verifier_sound`).
> Le **Niveau C** (vérification d'une implémentation impérative) n'est pas
> réalisé. La correspondance Python ↔ modèle, la normalisation Unicode et le
> contenu du dictionnaire réel restent des obligations séparées (voir
> `docs/trust-boundary.md`).

## 1. Versions et reproductibilité

| Élément | Valeur |
|---|---|
| Lean | `leanprover/lean4:v4.36.0` (`lean/lean-toolchain`) |
| Lake | 5.0.0 |
| Mathlib | `v4.36.0` (épinglé dans `lean/lakefile.lean`) |
| Axiomes autorisés | `propext`, `Classical.choice`, `Quot.sound` |
| `sorryAx` | **aucun** (contrôlé par `Mots/Axioms.lean`) |

Installation : `elan` (https://leanprover-community.github.io/get_started.html),
puis, depuis `lean/` :

```powershell
lake exe cache get      # télécharge les .olean de Mathlib (plusieurs Go)
lake build              # compile Mots.Basic, Order, Search, Verify, Reference
lake env lean Mots/Axioms.lean
```

## 2. Ce que contiennent les fichiers

| Fichier | Contenu |
|---|---|
| `Mots/Basic.lean` | `Word`, `delAt`, `swp`, `SupOp`, `IntOp`, `Step` ; versions calculables `isDel`, `isSwp`, `stepB` et leur équivalence (`stepB_iff`) ; spécifications `PathFrom` (liste) et `Reach` (inductive) et leur équivalence (`reach_iff_pathFrom`) ; `Reach.nodup`, `Reach.length_ge`. |
| `Mots/Order.lean` | Ordre D4 : `Better`, `Ge`, `lastLen`, totalité (`better_trichotomy`), transitivité, asymétrie, stabilité par ajout en tête (`ge_cons`), choix `pick` et ses propriétés. |
| `Mots/Search.lean` | Énumération calculable des successeurs (`successorsL`), algorithme `best`, validité (`best_valid`), optimalité (`best_dominates`, `optimal`, `optimal_longest`). |
| `Mots/Verify.lean` | Contrôle d'admissibilité `verifier` et sa correction (`verifier_sound`). |
| `Mots/DP.lean` | Miroir formel de la DP à état réduit de `mots.py` (`bestDP`) et preuve d'équivalence avec `best` (`bestDP_valid`, `bestDP_dominates`, `bestDP_optimal`, `bestDP_eq_best`). |
| `Mots/Spec.lean` | Pont avec la spécification mathématique : `SpecPath` et équivalence sous domaine (`pathFrom_iff_specPath`, `optimal_spec`, `optimal_strict`), unicité (`eq_best_of_dominates`), alphabet `Σ` (`SigmaWord`, `Reach.sigmaWord`, `sigma_lex_iff`). |
| `Mots/Reference.lean` | Rend `best` exécutable sur de petits dictionnaires (`lake env lean --run`) ; les trois exemples sont aussi des théorèmes prouvés par `decide`. |
| `Check.lean` | Exécute `best` sur la clôture atteignable du mot (`clotures/<mot>.txt`) et affiche la suite, à comparer à `mots.py`. |
| `Main.lean` | Exécutable natif `mots_verifie` : même moteur `Mots.best`, analyse d'arguments, validation des entrées (`a-z`, `--min ≥ 1`), vérification d'admissibilité à l'exécution. |
| `Mots/Axioms.lean` | `#print axioms` sur 53 théorèmes (+1 lemme-pont contrôlé dans `Main.lean`). |

## 3. Le modèle

Un **mot** est une liste de caractères : `abbrev Word := List Char`. Le modèle
ne fixe pas l'alphabet ; il raisonne sur des mots quelconques. Le sous-modèle
sur l'alphabet `a-z` (fermeture, ordre) est formalisé dans `Mots/Spec.lean` ;
la normalisation Unicode reste du ressort de `mots.py`, non formalisée.

```lean
def delAt (w : Word) (i : Nat) : Word := w.take i ++ w.drop (i + 1)
def swp (w : Word) (i j : Nat) : Word :=
  (w.set i (w.getD j 'a')).set j (w.getD i 'a')

def SupOp (a b : Word) : Prop := ∃ i, i < a.length ∧ b = delAt a i
def IntOp (a b : Word) : Prop :=
  ∃ i j, i < j ∧ j < a.length ∧ a.getD i 'a' ≠ a.getD j 'a' ∧ b = swp a i j
def Step (D : Finset Word) (m : Nat) (a b : Word) : Prop :=
  (SupOp a b ∨ IntOp a b) ∧ b ∈ D ∧ m ≤ b.length
```

Points importants :

* `IntOp` exige `i < j`, donc deux positions **distinctes**, et
  `a.getD i 'a' ≠ a.getD j 'a'` : échanger deux lettres identiques **n'est pas**
  une transition (D3).
* `Step` autorise un mot de départ hors de `D` (D1) : seule la cible doit
  appartenir à `D`.
* `stepB_iff` prouve que le test exécutable `stepB` coïncide exactement avec
  `Step`. C'est ce qui autorise à exécuter l'algorithme sans trahir la
  spécification.

Un **chemin admissible** depuis l'état `(vis, w)` est défini de deux façons
équivalentes :

* `PathFrom D m vis w q` : `w ∈ vis`, `q.head? = some w`, `q.Nodup`, les mots
  après le premier sont hors de `vis`, et `q.IsChain (Step D m)` ;
* `Reach D m vis w q` : version inductive (`stop` / `more`), utilisée pour les
  inductions.

`reach_iff_pathFrom` prouve l'équivalence. `Reach.nodup` donne l'absence de
répétition, `Reach.length_ge` donne `m ≤ x.length` pour tout mot du chemin après
le premier.

## 4. Ordre de départage D4

```lean
abbrev Better (a b : List Word) : Prop :=
  a.length > b.length ∨
  (a.length = b.length ∧ lastLen a < lastLen b) ∨
  (a.length = b.length ∧ lastLen a = lastLen b ∧ a < b)

abbrev Ge (a b : List Word) : Prop := a = b ∨ Better a b
```

`Better a b` signifie « `a` est strictement préférée à `b` » : suite plus
longue, puis mot final plus court, puis tuple plus petit. `better_trichotomy`
prouve que c'est un ordre strict **total** ; `better_trans` et `better_asymm`
donnent transitivité et asymétrie. `Ge.length_le` en déduit qu'une suite au
moins aussi bonne n'est pas plus courte.

## 5. Algorithme et théorèmes

Les successeurs sont **engendrés** à partir du mot courant, comme dans
`mots.py`, et non par balayage du dictionnaire :

```lean
def deletions (w : Word) : List Word := (List.range w.length).map (delAt w)
def swaps (w : Word) : List Word :=
  (List.range w.length).flatMap fun i =>
    (List.range w.length).map fun j => swp w i j
def successorsL (D : Finset Word) (m : Nat) (w : Word) : List Word :=
  (candidates w).filter fun v => stepB D m w v
```

`mem_successorsL_of_step` et `step_of_mem_successorsL` prouvent que cette
énumération est **exacte** : elle contient tous les successeurs et rien d'autre.

L'algorithme parcourt toutes les options et garde la meilleure :

```lean
def best (D : Finset Word) (m : Nat) : Nat → Word → Finset Word → List Word
  | 0, w, _ => [w]
  | n + 1, w, vis =>
      ((successorsL D m w).filter fun v => decide (v ∉ vis)).foldl
        (fun acc v => pick acc (w :: best D m n v (insert v vis))) [w]
```

`best` est une recherche exhaustive à carburant : elle essaie « s'arrêter » et
« continuer par chaque successeur non visité », sans mémoïsation. Elle est donc
exacte mais potentiellement coûteuse ; le carburant ne sert qu'à garantir la
terminaison structurelle.

### Théorèmes (tous dans `Mots/Search.lean`)

| Théorème | Énoncé informel |
|---|---|
| `best_valid` | Le résultat de `best` est un chemin admissible (`Reach`) dès que `D ⊆ S`, `vis ⊆ S`, `w ∈ S`, `w ∈ vis`. |
| `verifier_sound` | Si `verifier D m start r = true`, alors `PathFrom D m {start} start r`. |
| `best_dominates` | Si `vis.card + fuel = S.card`, aucune suite admissible ne bat le résultat de `best` au sens de `Ge`. |
| `optimal` | **Théorème principal** : avec `fuel = |insert start D| - 1`, `best` renvoie un chemin admissible depuis `start` (départ hors `D` autorisé) qui domine **toutes** les suites admissibles. |
| `optimal_longest` | Corollaire : la suite renvoyée est de **longueur maximale** parmi toutes les suites admissibles. |
| `bestDP_valid` / `bestDP_dominates` / `bestDP_optimal` | L'algorithme à état réduit de `mots.py` (visités réinitialisés après suppression), formalisé dans `Mots/DP.lean`, est valide et optimal au sens de l'ensemble complet des visités, sous l'invariant `SegInv`. |
| `bestDP_eq_best` | À carburant suffisant égal, `bestDP` et `best` renvoient **exactement la même suite**. |
| `pathFrom_iff_specPath` / `optimal_spec` | Sous `m ≤ |start|`, `PathFrom` = chemin admissible de la spécification (§5.1, tous les mots `≥ m`), et `best` y est optimal. |
| `eq_best_of_dominates` | **Unicité** : toute suite admissible dominante égale le résultat de `best`. |
| `Reach.sigmaWord` / `sigma_lex_iff` | Si départ et dictionnaire sont sur `a-z`, le chemin reste sur `a-z` ; l'ordre lexicographique de Lean y coïncide avec celui de la spécification. |
| `best_short_start` / `best_short_start_canonical` / `bestDP_short_start_canonical` | Hors domaine (`\|start\| < m`) : aucun successeur, le résultat est exactement `[start]` (pour tout carburant pour `best`). |
| `pathFrom_short_start_eq` | Hors domaine, `[start]` est le **seul** chemin admissible du modèle. |
| `best_empty_dict` | Dictionnaire vide : aucun successeur, le résultat est `[start]`. |
| `isSigmaWordB_eq_true`, `mem_parseDict` | Contrat d'entrée formalisé : le prédicat `a-z` calculable (`isSigmaWordB`, pendant de `Main.isSigmaWord`) et le parsing « lignes normalisées → `Finset` sur `Σ`, mots `≥ m`, doublons fusionnés » (`parseDict`, commun aux deux chargeurs). |
| `optimal_spec_sigma` | Corollaire groupé : sous domaine + départ et dictionnaire sur `Σ`, la suite calculée est un `SpecPath` dont tous les mots sont sur `Σ` et `≥ m`. |

Pourquoi `|insert start D| - 1` suffit : tout mot d'un chemin appartient à
`insert start D` (`Reach.mem`), et les mots sont deux à deux distincts
(`Reach.nodup`) ; un chemin compte donc au plus `|insert start D|` mots, soit
au plus `|insert start D| - 1` transitions.

## 6. Contrôle des axiomes

```powershell
cd lean
lake env lean Mots/Axioms.lean
```

Sortie attendue (extrait) :

```
'Mots.optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'Mots.optimal_longest' depends on axioms: [propext, Classical.choice, Quot.sound]
'Mots.verifier_sound' depends on axioms: [propext, Classical.choice, Quot.sound]
'Mots.bestDP_eq_best' depends on axioms: [propext, Classical.choice, Quot.sound]
```

La présence de `sorryAx` signalerait une preuve incomplète ; elle est absente.

## 7. Exécution et comparaison avec `mots.py`

Petits dictionnaires (aucune dépendance au fichier de 85 574 mots) :

```powershell
cd lean
lake env lean --run Mots/Reference.lean
```

```
exemple1 (abac, min=1) : abac > aabc > baac > baca
exemple2 (chien, min=2) : chien > chine > cine > nice > nie > ne > en
exemple3 (abc, min=1) : abc > ab > a
```

Ces trois sorties coïncident avec `mots.py` sur les mêmes dictionnaires
(fichiers fournis dans `lean/exemples/`) :

```powershell
python mots.py abac --dico lean/exemples/abac.txt --min 1
python mots.py abc  --dico lean/exemples/abc.txt  --min 1
python mots.py chien --dico lean/exemples/chien.txt
```

Sur le vrai dictionnaire, on restreint `D` à la **clôture atteignable** depuis
le départ :

```powershell
python tools/closure.py chien --out lean/clotures/chien.txt
cd lean
lake env lean --run Check.lean chien
```

`Check.lean` prend le mot en argument (défaut `chien`) et lit
`clotures/<mot>.txt`, surchargeable par la variable `MOTS_DICO`. Un chemin
admissible ne quitte jamais la clôture, donc l'optimum est préservé : le
résultat doit être identique à `mots.py` sur le dictionnaire complet.

Résultats mesurés le 13/12/2026 :

| Mot | Clôture | Lean `best` | `mots.py` (dictionnaire complet) |
|---|---|---|---|
| `chien` | 13 mots | 7 mots, 18 ms | 7 mots |
| `porte` | 19 mots | 7 mots, 25 ms | 7 mots |
| `amuserais` | 66 mots | 18 mots, 31,4 s | 18 mots |

Les suites sont identiques **mot pour mot**. À titre de contrôle, exécuter
directement sur `../mots_fr.txt` (via `MOTS_DICO`) donne la même suite pour
`chien` ; le chargement du `Finset` de 85 574 mots prend toutefois environ
**706 s** (insertion quadratique) et la recherche environ 6 s, d'où l'intérêt
de la clôture.

## 8. Exécutable natif (Niveau B)

`lean/Main.lean` définit une cible `lean_exe` dont le moteur est **exactement**
`Mots.best`, compilé en binaire natif par Lean :

```powershell
cd lean
lake build mots_verifie
./.lake/build/bin/mots_verifie.exe chien --dico clotures/chien.txt
```

Ce qui est couvert par la chaîne de confiance :

| Partie | Statut |
|---|---|
| Recherche de la suite | **prouvée** : c'est `Mots.best` (`optimal`, `optimal_longest`) |
| Lecture du fichier, découpage, `trimAscii` | code non prouvé, courte surface ; contrat `parseDict` formalisé (Phase 5) |
| Analyse des arguments (`--dico`, `--min`, `--strict`) | code non prouvé, testé de bout en bout (`tests/test_lean_cli.py`) ; validations pures avant chargement (Phase 6) ; prédicat `a-z` prouvé égal au prédicat formalisé (`isSigmaWord_eq_isSigmaWordB`) |
| Affichage | code non prouvé |
| Contrôle final de la suite | `verifier` (Bool) : départ, `Nodup`, cibles dans `D`, longueurs, transitions `stepB` ; **prouvé correct** par `verifier_sound` (si `verifier` accepte, la suite satisfait `PathFrom`) |

Le contrôle final ne prouve pas l'optimalité (c'est déjà le rôle de `optimal`) ;
il garantit qu'une erreur d'I/O ou d'affichage ne peut pas faire passer une
suite inadmissible pour valide. En cas d'échec, le programme sort avec le
code 3.

Temps mesurés sur les clôtures fournies (binaire natif, dictionnaire chargé) :

| Mot | Clôture | `mots_verifie` | `lean --run Check.lean` |
|---|---|---|---|
| `chien` | 13 mots | 1 ms | 18 ms |
| `porte` | 19 mots | 1 ms | 25 ms |
| `amuserais` | 66 mots | 4,25 s | 31,4 s |

Le dictionnaire complet reste coûteux à charger (insertion quadratique dans un
`Finset`, ~12 min) ; la clôture atteignable est la méthode recommandée.

### Comparaison automatique avec `mots.py`

```powershell
python tools/compare_lean.py                  # 18 mots variés
python tools/compare_lean.py --longueur 4     # tous les départs de 4 lettres
python tools/compare_lean.py --echantillon 100
```

Pour chaque mot, le script calcule la clôture, exécute `mots_verifie` dessus,
exécute `mots.py` sur le dictionnaire complet, et compare les suites **mot pour
mot**. Résultat au 13/12/2026 : aucune divergence sur les 18 mots par défaut,
sur tous les mots de 2, 3 et 4 lettres testés, ni sur l'échantillon aléatoire.

## 9. Ce qui n'est pas prouvé

* **Le code Python exécuté n'est pas certifié par Lean.** Ce qui est prouvé,
  c'est l'**algorithme** que `mots.py` implémente : `Mots/DP.lean` formalise
  sa DP à état réduit et démontre `bestDP_eq_best`. La fidélité du code
  Python à `bestDP` est établie par audit de code et par des tests
  différentiels exhaustifs sur le petit domaine (~570 000 comparaisons à
  l'oracle), pas par une preuve machine sur CPython. C'est le **Niveau A**
  pour Python ; `mots_verifie`, lui, exécute directement `best`/`bestDP`.
* **Normalisation Unicode.** `Word = List Char` ne modélise ni les minuscules,
  ni NFD, ni la suppression des accents. Le filtre `a-z` des entrées est
  prouvé correct *sous* l'hypothèse d'entrées déjà dans `Σ`
  (`Reach.sigmaWord`, `sigma_lex_iff`), et appliqué par les deux CLI ;
  `ν` elle-même reste testée, pas prouvée.
* **Dictionnaire.** `D` est un `Finset` fini quelconque. La preuve ne dit rien
  du contenu de `mots_fr.txt`, de sa provenance ni de sa qualité linguistique.
* **Performance.** La terminaison est prouvée, mais aucune borne de complexité
  ne l'est. `best` est une recherche exhaustive sans mémoïsation ; sur le vrai
  dictionnaire, le chargement du `Finset` est quadratique (~706 s pour
  85 574 mots) et la recherche plus lente que sur la clôture. C'est une limite
  de l'**exécution**, pas de la preuve.
* **`--arbre`.** Mode d'affichage énumératif non formalisé (ses budgets et sa
  troncature signalée sont spécifiés et testés, cf. spécification §10.8) ;
  `--strict` est en revanche couvert au niveau modèle (`optimal_strict`).
* **Hors domaine.** `optimal` vaut pour tout `start` ; sous `|start| ≥ m`,
  `optimal_spec` donne l'optimalité au sens de la spécification. Hors
  domaine, le comportement du modèle est entièrement caractérisé
  (`best_short_start`, `pathFrom_short_start_eq` : résultat `[start]`,
  seul chemin du modèle, qui n'est pas un `SpecPath`). La garde
  « mot hors domaine » des CLI reste du code d'interface (testé), pas un
  théorème sur les programmes construits.

## 10. Frontière de confiance (résumé)

| Affirmation | Statut |
|---|---|
| `Step` = suppression ou interversion, cible dans `D`, longueur `≥ m` | **prouvé** (`stepB_iff`) |
| `PathFrom` et `Reach` définissent le même ensemble de chemins | **prouvé** (`reach_iff_pathFrom`) |
| Un chemin n'a pas de répétition et ses mots font `≥ m` | **prouvé** (`Reach.nodup`, `Reach.length_ge`) |
| `best` renvoie un chemin admissible | **prouvé** (`best_valid`) |
| `best` est optimal pour le départage D4 | **prouvé** (`optimal`, `best_dominates`) |
| La sortie est de longueur maximale | **prouvé** (`optimal_longest`) |
| La DP à état réduit de `mots.py` calcule la même suite que `best` | **prouvé** (`bestDP_valid`, `bestDP_dominates`, `bestDP_eq_best`) |
| Chemins de la spécification (domaine `|start| ≥ m`) = `PathFrom` | **prouvé** (`pathFrom_iff_specPath`, `optimal_spec`) |
| Unicité du résultat départagé | **prouvé** (`eq_best_of_dominates`) |
| Alphabet `a-z` : fermeture et ordre lexicographique | **prouvé** sous entrées `Σ` (`Reach.sigmaWord`, `sigma_lex_iff`) |
| Cas limites : hors domaine, dictionnaire vide | **prouvé** (`best_short_start`, `pathFrom_short_start_eq`, `best_empty_dict`) |
| `mots.py` implémente `bestDP` | **testé exhaustivement sur le petit domaine + audit de code**, non prouvé sur CPython |
| `mots_verifie` exécute `Mots.best` sur le dictionnaire chargé | **moteur prouvé**, I/O et arguments testés |
| Normalisation, alphabet, dictionnaire | **testé / choix éditorial**, non prouvé |
| Complexité | **non couvert** |

Voir `docs/trust-boundary.md` pour la version détaillée et
`docs/specification.md` (tableau R1–R24) pour le statut exigence par exigence.
