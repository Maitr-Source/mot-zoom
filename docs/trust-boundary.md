# Frontière de confiance

> Ce document dit exactement **ce qui est prouvé, ce qui est testé, et ce qui
> est seulement supposé** dans ce dépôt. Il doit être lu avant toute
> affirmation du type « le programme est correct ».

## Résumé

| Question | Réponse |
|---|---|
| Y a-t-il une preuve formelle machine-vérifiée ? | **Oui, pour le modèle et l'algorithme de référence Lean** (`lean/Mots/*.lean`). |
| Le fichier `mots.py` est-il certifié ? | **Non.** C'est le **Niveau A** du plan : la référence Lean est certifiée, Python est comparé à cette référence par des tests. Le Niveau B (génération de code) n'est réalisé que pour le **cœur de recherche** (`mots_verifie`) ; le Niveau C (vérification impérative) n'est pas réalisé. |
| Existe-t-il un exécutable au moteur prouvé ? | **Oui** : `mots_verifie`, compilé depuis `lean/Main.lean`, appelle exactement `Mots.best`. La lecture du dictionnaire, les arguments et l'affichage restent hors preuve. |
| Le programme est-il testé ? | Oui : oracle exhaustif indépendant + tests unitaires + vérification croisée sur le vrai dictionnaire. |
| La suite affichée est-elle contrôlée à l'exécution ? | Oui, `verifier_suite()` vérifie l'admissibilité avant affichage et provoque une erreur si elle est violée. |
| Reste-t-il des `sorry` ou des axiomes ajoutés ? | Non. `Mots/Axioms.lean` ne montre que `propext`, `Classical.choice`, `Quot.sound`. |

## 1. Chaîne de confiance

| Couche | Fichier | Statut |
|---|---|---|
| Spécification mathématique | `docs/specification.md` | Rédigée ; **validation humaine en attente** |
| Modèle formel Lean | `lean/Mots/Basic.lean` | **Prouvé** : opérations, transitions, chemins, équivalence des deux spécifications |
| Ordre de départage D4 | `lean/Mots/Order.lean` | **Prouvé** : ordre strict total, transitif, stable par préfixe |
| Algorithme de référence | `lean/Mots/Search.lean` | **Prouvé** : validité, terminaison, optimalité |
| Contrôle d'admissibilité | `lean/Mots/Verify.lean` | **Prouvé** : `verifier_sound` (accepté ⇒ `PathFrom`) |
| Contrôle des axiomes | `lean/Mots/Axioms.lean` | **Aucun `sorryAx`** |
| Exécutable natif (Niveau B) | `lean/Main.lean` | **Moteur prouvé** (`Mots.best`) ; I/O, arguments et affichage non prouvés ; contrôle d'admissibilité `verifier` |
| Implémentation Python | `mots.py` | **Non certifiée** ; comparée à l'oracle et à la référence |
| Oracle exhaustif indépendant | `tests/reference_oracle.py` | Réimplémentation séparée des règles |
| Tests de comparaison | `tests/test_*.py` | Empiriques |
| Vérification croisée sur le vrai dictionnaire | `tests/crosscheck_real_dict.py` | Empirique, reproductible |
| Réfutation de l'ancienne version | `tests/find_counterexample_v1.py` | Contre-exemple exécutable |

## 2. Ce qui est prouvé par Lean

Les théorèmes sont énoncés dans `Mots/Search.lean` et contrôlés par
`Mots/Axioms.lean`. Ils portent sur **un dictionnaire fini quelconque**
(`D : Finset Word`) et une longueur minimale `m : Nat`.

| Théorème | Ce qu'il établit |
|---|---|
| `stepB_iff` | Le test exécutable `stepB` coïncide exactement avec la relation `Step` (suppression ou interversion, cible dans `D`, longueur `≥ m`). |
| `reach_iff_pathFrom` | Les deux définitions d'un chemin admissible (`Reach` inductive et `PathFrom` en forme de liste) sont équivalentes. |
| `Reach.nodup` | Aucun mot n'apparaît deux fois dans un chemin. |
| `Reach.length_ge` | Tout mot d'un chemin après le premier a une longueur `≥ m`. |
| `best_valid` | Le résultat de `best` est un chemin admissible, avec le bon mot de départ. |
| `best_dominates` | Aucun chemin admissible n'est préféré au résultat de `best` par l'ordre D4. |
| `optimal` | **Théorème principal** : avec un carburant suffisant (`|insert start D| - 1`), `best` renvoie un chemin admissible qui domine toutes les suites admissibles. |
| `optimal_longest` | La suite renvoyée est de **longueur maximale** (et pas seulement maximale au sens « non extensible »). |

Cela couvre les exigences de correction, d'absence de répétition, de
terminaison et d'optimalité du plan pour l'**algorithme de référence**.

**Portée.** Ces théorèmes certifient `Mots.best`, une recherche exhaustive sur
les chemins simples. Ils ne certifient **pas** `mots.py`, ni la réduction
d'état de sa programmation dynamique, ni la normalisation Unicode, ni le
dictionnaire.

## 3. Ce qui repose encore sur un argument, pas sur une preuve machine

L'exactitude de la **DP Python** (à ne pas confondre avec la référence Lean)
repose sur quatre faits, énoncés dans `docs/algorithm-analysis.md` :

1. Une **suppression** raccourcit strictement le mot : la longueur ne fait que
   décroître le long d'un chemin.
2. Conséquence : un mot déjà visité à une longueur supérieure ne peut jamais
   réapparaître.
3. Une **interversion** conserve la longueur *et* le multiensemble de lettres :
   on reste dans la même classe d'anagrammes, seul lieu où une répétition est
   possible.
4. Donc l'état `(mot, mots déjà visités dans sa classe)` contient toute
   l'information nécessaire, et la programmation dynamique sur cet état est
   **exacte**.

Terminaison : le couple `(longueur du mot, |classe| − |visités|)` décroît
lexicographiquement à chaque transition.

Ces faits sont simples et vérifiables à la main, mais **ils ne sont pas
vérifiés par l'assistant de preuve** : la formalisation Lean porte sur
l'algorithme exhaustif `best`, qui garde l'ensemble **complet** des mots
visités. La preuve que la DP Python calcule la même chose que `best` reste donc
une obligation séparée.

## 4. Validation empirique (ce qu'elle couvre réellement)

* `python -m unittest discover -s tests -v` exécute **92 tests** : normalisation
  et chargement du dictionnaire, transitions, admissibilité des chemins,
  garde-fou d'affichage, cas limites et comparaison à l'oracle.
* `tests/test_reference_comparison.py` compare `mots.py` à un oracle
  exhaustif indépendant sur de petits dictionnaires (y compris le départage
  des ex æquo).
* `tests/crosscheck_real_dict.py` compare la DP à une énumération exhaustive
  de **tous les chemins simples** sur le vrai dictionnaire :
  * tous les mots de 4 lettres (1 784),
  * tous les mots de 5 lettres (4 314),
  * tous les mots de 6 lettres (8 243),
  * un échantillon des longueurs 7 et 8.
  Résultat au moment de la rédaction : **aucune divergence**, y compris sur
  l'ordre exact des suites.
* `tests/find_counterexample_v1.py` **réfute** l'optimalité de
  `archive/mots_v1.py` : sur le dictionnaire `{aabc, abac, baac, baca}` et le
  départ `abac`, l'ancienne version renvoie 3 mots alors que l'optimum en
  compte 4. C'est une réfutation empirique de l'ancienne version (pas une
  preuve contre toutes ses entrées), et la nouvelle version passe ce cas.
* `tests/scan_all_words.py` vérifie que la suite renvoyée depuis **chacun**
  des 85 574 mots de départ est admissible (0 anomalie, 1,4 s au total,
  au plus 259 états et 1,8 ms pour un mot isolé). Il ne vérifie pas
  l'optimalité.
* `lean/Mots/Reference.lean` exécute la **référence certifiée** sur de petits
  dictionnaires ; `lean/Check.lean` l'exécute sur la **clôture atteignable**
  du mot (restriction qui préserve l'optimum) et compare à `mots.py`. Voir
  `docs/lean.md`.
* `lean/Main.lean` compile le même moteur en exécutable natif
  (`mots_verifie.exe`). `tools/compare_lean.py` compare automatiquement cet
  exécutable à `mots.py` (clôture ↔ dictionnaire complet) sur une liste de
  mots, tous les départs d'une longueur donnée (`--longueur`) ou un échantillon
  aléatoire (`--echantillon`). C'est empirique, mais cela teste le vrai binaire
  et pas seulement l'interpréteur Lean.

**Limite explicite** : ces tests ne constituent pas une preuve pour toutes les
entrées. Ils ne couvrent pas non plus le dictionnaire lui-même (choix
éditorial), ni les mots de plus de 6 lettres de façon exhaustive.

## 5. Ce qui n'est pas couvert

* **`mots.py` n'est pas formellement relié à Lean.** Aucun test, même
  exhaustif sur un petit domaine, ne démontre une équivalence pour toutes les
  entrées. C'est la limite du Niveau A.
* **L'exécutable `mots_verifie` n'est pas `mots.py`.** Son moteur est prouvé,
  mais la lecture du fichier, l'analyse des arguments et l'affichage sont du
  code Lean non prouvé. Il ne certifie pas non plus le dictionnaire : il fait
  confiance au fichier qu'on lui donne. Comme pour tout développement Lean
  compilé, le **compilateur et le runtime** font partie de la chaîne de
  confiance ; la preuve garantit l'énoncé, pas le comportement du code machine
  en cas de bug du compilateur.
* **Le dictionnaire n'est pas une vérité linguistique.** `mots_fr.txt` est un
  filtre de Lexique 3.83 (fréquence ≥ 0,1 par million, entrées non
  capitalisées). Des mots rares ou familiers peuvent manquer, et des entrées
  limites peuvent être présentes : emprunts lexicalisés (`parking`, `jazz`),
  termes historiques (`reich`), formes désuètes. Aucune liste anglaise n'a été
  fusionnée, contrairement à la version précédente.
* **Les accents sont fusionnés** : `élève` et `eleve` sont le même mot. C'est
  une décision de spécification, pas une propriété du français. La
  normalisation Unicode n'est pas formalisée.
* **`--arbre` peut tronquer** l'énumération (plafond 50 et budget 200 000
  nœuds). Le programme l'indique alors explicitement ; il ne présente jamais
  une liste tronquée comme complète.
* **`--strict`** (départ obligatoirement dans `D`) n'est pas formalisé dans
  Lean.
* **La performance n'est pas prouvée** : la terminaison l'est, mais aucune
  borne de complexité ne l'est. `best` est exhaustif sans mémoïsation ; la DP
  Python est plus rapide mais non certifiée. Sur le vrai dictionnaire, charger
  les 85 574 mots dans un `Finset` prend ~706 s (insertion quadratique) ; on
  exécute donc la recherche sur la clôture atteignable (`tools/closure.py`),
  ce qui préserve l'optimum.
* **Unicité du départage.** `optimal` prouve que le résultat domine toute
  autre suite (donc que sa longueur est maximale). L'unicité du tuple maximal
  n'est pas énoncée comme théorème séparé.

## 6. Niveaux du plan

| Niveau | Contenu | État |
|---|---|---|
| **A** | Référence certifiée en Lean, Python testé contre elle | **Atteint** |
| **B** | Génération de code exécutable depuis Lean | **Partiel** : `mots_verifie` est généré depuis `Mots.best` (moteur prouvé) ; I/O et interface non prouvées |
| **C** | Vérification d'une implémentation impérative (Dafny) | Non réalisé |

> **Ne jamais présenter le Niveau A comme une preuve formelle du fichier
> Python.** C'est précisément ce que le plan interdit.

## 7. Versions et reproductibilité

| Élément | Version / valeur |
|---|---|
| Python | 3.10.11 |
| Dépendances Python | aucune (stdlib uniquement) |
| Dictionnaire | Lexique 3.83, seuil 0,1 / million → 85 574 mots |
| SHA-256 de `mots_fr.txt` | `910E5E381B81EA272286A0C7C9101E48DCFA85190AC1FF308397F00231B77BEB` |
| Lean 4 | **4.36.0** (`leanprover/lean4:v4.36.0`) |
| Lake | 5.0.0 |
| Mathlib | **v4.36.0** (épinglé dans `lean/lakefile.lean`) |
| Dafny | non utilisé |

Les scripts de reconstruction du dictionnaire, les commandes de test et les
commandes Lean sont documentés dans `README.md`, `docs/lean.md` et
`docs/specification.md`.
