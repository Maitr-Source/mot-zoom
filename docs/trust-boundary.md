# Frontière de confiance

> Ce document dit exactement **ce qui est prouvé, ce qui est testé, et ce qui
> est seulement supposé** dans ce dépôt. Il doit être lu avant toute
> affirmation du type « le programme est correct ».

## Résumé

| Question | Réponse |
|---|---|
| Y a-t-il une preuve formelle machine-vérifiée ? | **Oui, pour le modèle et l'algorithme de référence Lean** (`lean/Mots/*.lean`). |
| Le fichier `mots.py` est-il certifié ? | **Non, pas par défaut.** C'est le **Niveau A** : la référence Lean est certifiée, Python est comparé à cette référence par des tests. Le **Niveau B** est réalisé pour le cœur (`mots_verifie`, moteur `Mots.best` prouvé) et accessible depuis Python via `--certifie` (délégation + revérification). Le Niveau C (Dafny) a été écarté en Phase 4. |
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
| Contrôle d'admissibilité | `lean/Mots/Verify.lean` | **Prouvé** : `verifier_sound` (accepté ⇒ `PathFrom`) et `verifier_complete` (admissible ⇒ accepté) |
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
| `bestDP_valid`, `bestDP_dominates`, `bestDP_eq_best` | La **DP à état réduit** de `mots.py` (visités réinitialisés après suppression), formalisée dans `Mots/DP.lean`, est valide, optimale, et renvoie **exactement la même suite** que `best`. |
| `pathFrom_iff_specPath`, `optimal_spec` | Sous le domaine `|start| ≥ m`, les chemins du modèle sont ceux de la spécification §5.1, et `best` y est optimal. |
| `eq_best_of_dominates` | **Unicité** du résultat départagé. |
| `Reach.sigmaWord`, `sigma_lex_iff` | Sur l'alphabet `a-z` : fermeture des chemins et ordre lexicographique conformes à la spécification. |
| `best_short_start`, `pathFrom_short_start_eq`, `best_empty_dict` | Cas limites : hors domaine (`|start| < m`) ou `D = ∅`, aucun successeur ; résultat `[start]`, seul chemin admissible du modèle. |
| `verifier_sound` | Tout résultat accepté par le contrôleur exécutable `verifier` est admissible. |
| `verifier_complete`, `chainOk_complete`, `verifier_best_canonical` | Réciproque : tout chemin admissible est accepté ; en particulier le contrôle interne de `mots_verifie` ne peut pas échouer sur la suite du moteur au carburant canonique (code 3 prouvé mort hors incidents IO). |
| `isSigmaWordB_eq_true`, `mem_parseDict`, `parseDict_subset_sigma`, `parseDict_length_ge`, `optimal_spec_sigma` | Contrat d'entrée après normalisation : prédicat `a-z` calculable, parsing « lignes → `Finset` sur `Σ`, mots `≥ m`, doublons fusionnés » formalisé ; corollaire domaine+alphabet. La normalisation `ν` (NFD/`Mn`/casse) elle-même reste testée, version Unicode épinglée (13.0.0 local / 15.0.0 CI, test de garde). |

Cela couvre les exigences de correction, d'absence de répétition, de
terminaison et d'optimalité du plan pour l'**algorithme de référence** et
pour l'**algorithme de la DP Python** (voir §3).

**Portée.** Ces théorèmes certifient les algorithmes `best`/`bestDP` du
modèle Lean et, par compilation native, le binaire `mots_verifie`.
Ils ne certifient **pas** que le code Python exécuté implémente
fidèlement `bestDP` (audit de code + tests exhaustifs, §3–4), ni la
normalisation Unicode, ni le dictionnaire. Le mode `mots.py --certifie`
délègue le calcul au binaire prouvé et revérifie son résultat
(architecture : `docs/architecture-correspondance.md`) ; le chemin par
défaut de `mots.py` reste non certifié au premier degré.

## 3. Ce qui repose encore sur un argument, pas sur une preuve machine

L'exactitude de l'**algorithme** de la DP Python est désormais
**prouvée en Lean** (`Mots/DP.lean`, `bestDP_eq_best`) : les quatre faits
ci-dessous (décroissance des longueurs, inaccessibilité des mots visités
plus longs, confinement d'une interversion dans sa classe d'anagrammes,
suffisance de l'état réduit) sont encapsulés dans l'invariant `SegInv` et
la preuve par induction sur le carburant.

Ce qui reste **argument + tests**, et non preuve machine :

* la **fidélité du code Python** à `bestDP` (génération des successeurs par
  classes d'anagrammes, mémoïsation, ordre des replis) — audit ligne à ligne
  et comparaison exhaustive à un oracle indépendant sur tout le petit
  domaine (`tests/test_exhaustive_small.py`, ~570 000 cas) ; aucune preuve
  ne porte sur l'exécution CPython elle-même ;
* la Normalisation Unicode et la version d'Unicode de l'interpréteur ;
* la terminaison de la récursion Python (la terminaison de `bestDP` est
  prouvée par carburant) et ses limites de pile en pratique — la CLI relève
  la limite (plafond 20 000) sur une grande pile et échoue bruyamment au-delà.

## 4. Validation empirique (ce qu'elle couvre réellement)

* `python -m unittest discover -s tests -v` exécute **186 tests** : normalisation
  et chargement du dictionnaire, transitions, admissibilité des chemins,
  garde-fou d'affichage, cas limites, comparaison à l'oracle, CLI de bout en
  bout (codes de sortie du contrat, `--arbre`, déterminisme à graine de hachage
  variable, chaîne de 1 099 maillons) et comparaison **exhaustive** à l'oracle
  sur tous les petits dictionnaires bornés (~570 000 cas, 0 divergence).
* `tests/test_properties.py` (Mission 2, Phase 7) vérifie des énoncés
  universels sur des générations reproductibles (graines fixes) :
  idempotence de `normaliser`, invariants du chargeur sur fichier sale,
  indépendance à l'ordre des lignes, reproductibilité inter-instances,
  invariants des suites sur dictionnaires aléatoires seedés ; gardes
  déterministes de performance par nombre d'états épinglé sur le vrai
  dictionnaire (`amuserais` : 104 états, `partiels` : 259 états, instance
  fraîche) et mots de longueur maximale (21 lettres, isolés).
* `tests/test_differential_lean.py` (Phase 7) compare, sur 24 petits
  dictionnaires aléatoires seedés, la suite du moteur Lean natif à la DP
  Python et à l'oracle exhaustif (accord triple). Échantillon génératif,
  pas équivalence prouvée.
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
  des 85 574 mots de départ est admissible (0 anomalie, 1,4 s, au plus 259 états
  (`partiels`) et 1,8 ms (`acerbe`) pour un mot isolé ; plus longue suite :
  18 mots depuis `amuserais`). Il ne vérifie pas l'optimalité.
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

* **Le chemin par défaut de `mots.py` n'est pas formellement relié à
  Lean.** Aucun test, même exhaustif sur un petit domaine, ne démontre
  une équivalence pour toutes les entrées : c'est la limite du Niveau A.
  Le mode `--certifie` (Phase 4) établit la correspondance pour le
  calcul délégué au binaire prouvé, avec revérification et exigence
  d'égalité à la DP ; tout désaccord est un échec bruyant (code 3).
* **L'exécutable `mots_verifie` n'est pas `mots.py`.** Son moteur est prouvé,
  son prédicat d'acceptation `a-z` est prouvé égal au prédicat formalisé
  (`isSigmaWord_eq_isSigmaWordB`), mais la lecture du fichier, l'analyse des
  arguments et l'affichage restent du code Lean non prouvé (contrats et
  tests d'interface : `docs/interfaces-rapport.md`, Phase 6 — ordre des
  validations aligné sur Python, mot absent → 2, hors domaine avant
  chargement). Il ne certifie pas non plus le dictionnaire : il fait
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
  une liste tronquée comme complète. (`--strict` est couvert au niveau
  modèle par `optimal_strict` ; son rejet en CLI est testé.)
* **La performance n'est pas prouvée** : la terminaison l'est, mais aucune
  borne de complexité ne l'est. `best` est exhaustif sans mémoïsation ; la DP
  Python est plus rapide. Sur le vrai dictionnaire, charger
  les 85 574 mots dans un `Finset` prend ~706 s (insertion quadratique) ; on
  exécute donc la recherche sur la clôture atteignable (`tools/closure.py`),
  ce qui préserve l'optimum.

## 6. Niveaux du plan

| Niveau | Contenu | État |
|---|---|---|
| **A** | Référence certifiée en Lean, Python testé contre elle | **Atteint** |
| **B** | Génération de code exécutable depuis Lean | **Partiel, chemin certifié établi** : `mots_verifie` est généré depuis `Mots.best` (moteur prouvé ; `bestDP` mesuré ~2× plus lent, non retenu) ; `mots.py --certifie` délègue à ce binaire avec revérification fail-safe ; I/O et interface restent en couche de confiance testée |
| **C** | Vérification d'une implémentation impérative (Dafny) | Non réalisé — écarté en Phase 4 (double chaîne de preuve, correspondance finale interrompue au runtime cible) |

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

## 8. Trusted Computing Base (inventaire Phase 8)

`docs/tcb.md` inventorie, affirmation par affirmation, les composants
dont la défaillance peut produire un faux résultat sans détection :
kernel Lean et axiomes (§2.1–2.2), compilateur/runtimé et cache Mathlib
(§2.3), couche I/O de `Main.lean` (§2.4), CPython 3.10.11/3.12 et
`unicodedata` (§2.5), identité non authentifiée du binaire moteur et
fichiers (§2.6), source Lexique non épinglée par hash (§2.7), chaîne CI
flottante jamais observée sur GitHub (§2.8), validation humaine de la
spécification en attente (§2.9). Ce document-ci dit ce qui est prouvé,
testé ou supposé ; `docs/tcb.md` dit **en quoi** la confiance consiste,
versions épinglées et modes de défaillance à l'appui.
