# mots.py — chaînes de mots par suppression et interversion

À partir d'un mot français, trouver la **plus longue suite de mots valides**
en n'utilisant que deux opérations, une à la fois :

| Opération | Condition |
|---|---|
| **Supprimer** une lettre | le mot obtenu doit exister dans le dictionnaire |
| **Intervertir** deux lettres (échanger leurs places) | le mot obtenu doit exister dans le dictionnaire |

Exemple :

```
$ python mots.py chien

  1. chien
  2. chine          <- on echange « e » et « n » (lettres 4 et 5)
  3. cine           <- on supprime « h » (lettre 2)
  4. nice           <- on echange « c » et « n » (lettres 1 et 3)
  5. nie            <- on supprime « c » (lettre 3)
  6. ne             <- on supprime « i » (lettre 2)
  7. en             <- on echange « n » et « e » (lettres 1 et 2)

Resultat : 6 operation(s), de « chien » a « en » (2 lettre(s)).
Suite optimale exacte (aucun budget, aucun resultat tronque).
```

## Installation

Aucune dépendance : Python 3.8+ et le fichier `mots_fr.txt` à côté du script.

```powershell
python mots.py chien
```

## Options

| Option | Effet |
|---|---|
| `--arbre` | affiche **toutes** les suites possibles (peut être tronquée, c'est signalé) |
| `--plafond N` | nombre maximum de suites affichées avec `--arbre` (défaut 50) |
| `--min N` | longueur minimale d'un mot (défaut 2) |
| `--strict` | exige que le mot de départ soit lui-même dans le dictionnaire |
| `--dico FICHIER` | utilise un autre dictionnaire (un mot par ligne) |
| `--stats` | affiche le nombre d'états explorés |
| `--certifie` | délègue le calcul au moteur Lean prouvé (`mots_verifie` compilé par `lake build mots_verifie`) puis revérifie son résultat ; voir `docs/architecture-correspondance.md` |

## Pourquoi le résultat est exact

L'algorithme ne fait **aucune recherche au hasard et n'utilise aucun budget** :

* une **suppression** raccourcit strictement le mot → un mot déjà vu ne peut
  jamais réapparaître ;
* une **interversion** conserve la longueur *et* le multiensemble de lettres →
  on reste dans la même classe d'anagrammes ; c'est le seul endroit où une
  répétition serait possible.

L'état de la programmation dynamique est donc
`(mot courant, mots déjà visités dans sa classe d'anagrammes)`, et non pas le
mot seul. Cet état contient toute l'information nécessaire, ce qui rend la
recherche **exacte** (et non pas seulement « bonne »).

Terminaison : à chaque transition, le couple
`(longueur du mot, taille de classe − mots visités)` décroît
lexicographiquement.

Coût : au plus `Σ |C| · 2^|C|` états sur les classes d'anagrammes `C`. Avec le
dictionnaire fourni, la plus grande classe contient 9 mots ; en pratique une
recherche examine quelques dizaines d'états (voir `--stats`).

Départage des ex æquo : suite la plus longue, puis mot final le plus court,
puis ordre lexicographique (résultat reproductible).

## Preuves formelles (Lean 4)

Le dossier `lean/` contient une formalisation **machine-vérifiée** du modèle et
de l'algorithme :

* modèle des opérations (`SupOp`, `IntOp`, `Step`) et version calculable dont
  l'équivalence est prouvée (`stepB_iff`) ;
* spécification des chemins en deux formes équivalentes (`PathFrom`, `Reach`) ;
* ordre de départage D4 (`Better`, `Ge`), prouvé total et transitif ;
* algorithme `best` et **preuve d'optimalité** (`Mots.optimal`) : la suite
  renvoyée est admissible et aucune suite admissible ne lui est préférée ;
* corollaire `optimal_longest` : la suite est de longueur maximale ;
* contrôle d'admissibilité `verifier` et sa correction (`verifier_sound`),
  utilisé par `mots_verifie` avant affichage.

Aucun `sorry`, aucun axiome ajouté : `Mots/Axioms.lean` montre que les
théorèmes ne dépendent que de `propext`, `Classical.choice` et `Quot.sound`.

La preuve porte sur le **modèle Lean**, pas sur `mots.py` : la correspondance
Python ↔ spécification, la normalisation Unicode et le contenu du dictionnaire
restent testés ou argumentés, pas prouvés. C'est le **Niveau A** du plan de
vérification (référence certifiée + Python testé) ; le **Niveau B** est réalisé
partiellement (`mots_verifie`, ci-dessous : moteur prouvé, I/O hors preuve) et
le Niveau C ne l'est pas. Voir `docs/lean.md` et `docs/trust-boundary.md`.

```powershell
cd lean
lake build
lake build mots_verifie                   # exécutable natif du cœur prouvé
lake env lean Mots/Axioms.lean            # contrôle des axiomes
lake env lean --run Mots/Reference.lean   # exemples exécutables
python ../tools/closure.py chien --out clotures/chien.txt
./.lake/build/bin/mots_verifie.exe chien --dico clotures/chien.txt
lake env lean --run Check.lean chien      # même comparaison via l'interpréteur
```

`mots_verifie` est le **Niveau B** : son moteur de recherche est la fonction
`Mots.best` prouvée, compilée en natif ; la lecture du dictionnaire, les
arguments et l'affichage restent hors preuve. Pour comparer automatiquement ce
binaire à `mots.py` :

```powershell
python tools/compare_lean.py                 # 18 mots variés
python tools/compare_lean.py --longueur 4    # tous les départs de 4 lettres
```

Lean et Mathlib sont épinglés (`lean/lean-toolchain`, `lean/lakefile.lean`) :
Lean `v4.36.0`, Mathlib `v4.36.0`. Le premier build télécharge le cache
Mathlib (plusieurs Go).

La version précédente (`archive/mots_v1.py`) **n'était pas exacte** : un
contre-exemple minimal est documenté dans `docs/algorithm-analysis.md`
(`abac` donne 3 mots au lieu de 4) et reproduit par
`python tests/find_counterexample_v1.py`. La version actuelle le corrige et un
test de non-régression le vérifie.

## Dictionnaire

`mots_fr.txt` contient **85 574 mots**, construit à partir du lexique
français [Lexique 3.83](http://www.lexique.org/) :

* entrées **non capitalisées** uniquement : les noms propres capitalisés de la
  source sont exclus ;
* fréquence cumulée (films + livres) **≥ 0,1 occurrence par million** ;
* lettres `a-z` uniquement, accents supprimés, longueur ≥ 2.

Le lexique est français, mais il contient des emprunts lexicalisés (`parking`,
`jazz`, `week-end`… sans tiret après normalisation) : ce sont des mots
employés en français. Il peut aussi conserver quelques entrées rares ou
désuètes — c'est un choix éditorial, pas une vérité linguistique (voir
`docs/trust-boundary.md`).

Les accents sont neutralisés : `élève`, `eleve` et `ÉLÈVE` désignent le même
mot. Deux graphies qui ne diffèrent que par les accents sont donc fusionnées.

Pour utiliser un autre dictionnaire, passe `--dico` : un mot par ligne,
minuscules, accents facultatifs. Pour reconstruire exactement `mots_fr.txt` :

```powershell
python tools/build_dictionnaire.py --telecharger
```

Le fichier obtenu est identique (même SHA-256).

## Structure du dépôt

```
mots.py                  programme principal
mots_fr.txt              dictionnaire (85 574 mots)
tools/build_dictionnaire.py  reconstruction du dictionnaire depuis Lexique 3.83
tools/closure.py         clôture atteignable (restriction qui préserve l'optimum)
tools/compare_lean.py    comparaison de l'exécutable Lean vérifié et de mots.py
archive/                 version précédente conservée pour l'audit
docs/audit.md            audit du comportement de la version précédente
docs/specification.md    spécification mathématique du jeu
docs/algorithm-analysis.md  analyse de l'algorithme et de son exactitude
docs/trust-boundary.md   ce qui est prouvé, testé, ou seulement supposé
docs/lean.md             preuves formelles Lean 4 : contenu, portée, limites
lean/                    formalisation Lean 4 (modèle, ordre D4, optimalité)
                         + exécutable natif `mots_verifie` (Niveau B)
tests/                   oracle exhaustif indépendant + tests unitaires
sitegrab/                outil séparé d'archivage web (miroir hors-ligne + WARC
                         pour la Wayback Machine), sans rapport avec la chaîne
                         de mots ci-dessus ; voir sitegrab/README.md
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

L'**oracle** (`tests/reference_oracle.py`) réimplémente les règles de façon
indépendante et calcule l'optimum par énumération exhaustive sur de petits
dictionnaires ; les tests comparent le programme à cet oracle.

Validation complémentaire :

```powershell
python tests/crosscheck_real_dict.py     # DP vs force brute, vrai dictionnaire
python tests/scan_all_words.py           # admissibilité sur les 85 574 départs
python tests/find_counterexample_v1.py   # réfute l'optimalité de v1
```

* `unittest` : **186 tests** (normalisation et chargement du dictionnaire,
  transitions, admissibilité des chemins, garde-fou d'affichage, comparaison
  à l'oracle, cas limites, CLI de bout en bout — codes de sortie, `--arbre`,
  déterminisme — comparaison **exhaustive** à l'oracle sur tous les petits
  dictionnaires bornés, ~570 000 cas, porte automatisée d'axiomes,
  authentification SHA-256 du moteur et du dictionnaire, budget moteur).
* `crosscheck_real_dict.py` : compare la DP à l'énumération exhaustive de
  **tous les chemins simples** sur le vrai dictionnaire — tous les mots de
  longueur 4, 5 et 6 (14 341 mots), plus des échantillons de longueur 7 et 8.
  Aucune divergence observée, ordre des suites compris.
* `scan_all_words.py` : calcule une suite depuis **chacun** des 85 574 mots et
  vérifie qu'elle est admissible. Résultat : 0 anomalie, 1,4 s, au plus 259 états
  et 1,8 ms pour un mot isolé. La plus longue suite trouvée
  fait 18 mots (`amuserais` → … → `es`).
* `find_counterexample_v1.py` : trouve et fige un contre-exemple où
  `archive/mots_v1.py` renvoie une suite plus courte que l'optimum.

> Un test ne démontre jamais une propriété pour *toutes* les entrées. Voir
> `docs/trust-boundary.md` pour la portée exacte de ce qui est garanti.
