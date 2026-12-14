# Audit de certification — Phase 1 (audit intégral, lecture seule)

**Objet.** État réel du dépôt `mot-zoom` au regard d'une certification formelle
intégrale : ce qui est **prouvé**, **testé**, **supposé** ou **non vérifié**.
Aucun code n'a été modifié pendant cette phase ; le seul fichier créé est le
présent rapport.

**Périmètre audité.** Tout le dépôt suivi par Git (52 fichiers, commit
`608e446`, branche `main`, remote `git@github.com:Maitr-Source/mot-zoom.git`) :
`mots.py`, `mots_fr.txt`, `tools/`, `tests/`, `lean/`, `docs/`, `archive/`,
`sitegrab/`.

**Honnêteté méthodologique.** Les preuves Lean n'ont **pas** été re-vérifiées
pendant cette phase : `lean/.lake/` (cache Mathlib + build, ~7,4 Go) a été
supprimé à la demande de l'utilisateur pour libérer de la place, et le
reconstruire est une modification de l'état de travail. Les résultats Lean
ci-dessous reposent donc sur (a) la lecture intégrale des scripts de preuve,
(b) l'absence statique de `sorry`/`unsafe`/axiome déclaré (recherches §6), et
(c) les exécutions antérieures consignées (§7), étiquetées comme historiques.
Tant qu'un `lake build` + contrôle d'axiomes frais n'aura pas tourné, le
statut exact est : *prouvé antérieurement, non re-vérifié en phase 1*.

---

## 1. Inventaire

| Composant | Contenu | Rôle dans la certification |
|---|---|---|
| `mots.py` (456 l.) | Programme principal : normalisation Unicode, chargement du dictionnaire, DP exacte à état `(mot, visités-dans-la-classe)`, énumération `--arbre` plafonnée, garde-fou `verifier_suite` à l'affichage | **Implémentation livrée, non certifiée** (Niveau A) |
| `lean/Mots/Basic.lean` (274 l.) | Modèle : `Word := List Char`, `SupOp`, `IntOp`, `Step`, versions Bool `isDel/isSwp/stepB`, `PathFrom`/`Reach` | Spécification formelle + équivalences prouvées |
| `lean/Mots/Order.lean` (201 l.) | Ordre D4 : `Better`, `Ge`, `pick`, trichotomie, transitivité, asymétrie, stabilité par préfixe | Départage prouvé total |
| `lean/Mots/Search.lean` (215 l.) | `successorsL` (engendrés), algorithme `best` à carburant, énumération exacte prouvée | **Cœur prouvé** : `best_valid`, `best_dominates`, `optimal`, `optimal_longest` |
| `lean/Mots/Verify.lean` (66 l.) | Contrôleur exécutable `verifier`/`chainOk` | **Prouvé** : `verifier_sound`, `chainOk_sound` |
| `lean/Main.lean` (113 l.) | Exécutable natif `mots_verifie` : `loadDict`, `parseArgs`, appel à `best`, revérification par `verifier` | Niveau B partiel : moteur prouvé, I/O non prouvées |
| `lean/Check.lean`, `lean/Mots/Reference.lean` | Exécution de `best` sur clôtures / petits dictionnaires, à titre de comparaison | Outils de test différentiel, sans assertions automatiques |
| `lean/Mots/Axioms.lean` | `#print axioms` sur 12 théorèmes | Contrôle manuel (non intégré au build par défaut) |
| `tools/closure.py` | Clôture atteignable via les successeurs Python | Restriction préservant l'optimum alléguée ; utilisée pour les comparaisons Lean |
| `tools/compare_lean.py` | Compare `mots_verifie` (sur clôture) à `mots.py` (dictionnaire complet), mot pour mot | Test différentiel (dépend du binaire construit) |
| `tools/build_dictionnaire.py` | Reconstruction de `mots_fr.txt` depuis Lexique 3.83 (téléchargement non épinglé par somme de contrôle) | Provenance des données |
| `tests/` (9 fichiers) | 92 tests `unittest` + oracle exhaustif indépendant + `crosscheck_real_dict.py`, `scan_all_words.py`, `find_counterexample_v1.py` | Validation empirique uniquement |
| `mots_fr.txt` | 85 574 mots, SHA-256 vérifié en phase 1 (= celui documenté) | Donnée d'entrée, choix éditorial |
| `archive/` | `mots_v1.py` (version **incorrecte**, contre-exemple `abac`) + ancien dictionnaire | Artefact historique de réfutation, hors certification |
| `sitegrab/` | Outil d'archivage web **sans rapport** avec le jeu (crawler, WARC, upload Internet Archive), dépendances non épinglées, aucun test | **Contamination de périmètre** : à exclure explicitement ou à auditer séparément |
| `docs/` | Spécification R1–R24, frontière de confiance, analyse v1, audit v1, doc Lean | Documentation honnête mais partiellement datée (voir §5.4) |

## 2. Matrice de statut (prouvé / testé / supposé / non vérifié)

### 2.1 Prouvé par Lean (machine-vérifié antérieurement, non re-vérifié en phase 1 — voir avertissement)

Sur le **modèle** (`D : Finset Word` quelconque, `Word = List Char`, `m : Nat`) :

- `stepB_iff`, `isDel_iff`, `isSwp_iff` : le test exécutable coïncide avec `Step`/`SupOp`/`IntOp`.
- `reach_iff_pathFrom` : les deux définitions d'un chemin admissible coïncident.
- `Reach.nodup`, `Reach.length_ge`, `Reach.mem`, `Reach.tail_notMem`, `Reach.head`.
- `better_trichotomy`, `better_trans`, `better_asymm`, `better_irrefl`, `ge_trans`,
  `Ge.length_le`, `ge_cons`, `better_cons_cons`, propriétés de `pick` (`ge_pick_left/right`, …).
- `mem_successorsL_of_step`, `step_of_mem_successorsL` : l'énumération engendrée est exacte.
- `best_valid` : `best` renvoie un chemin admissible (`Reach`) sous `D ⊆ S`, `vis ⊆ S`, `w ∈ S ∩ vis`.
- `best_dominates` : avec `vis.card + fuel = S.card`, aucun chemin admissible ne bat le résultat au sens `Ge`.
- **`optimal`** : avec `fuel = |insert start D| − 1`, `best` renvoie un `PathFrom` qui domine **toutes** les suites admissibles.
- `optimal_longest` : longueur maximale.
- `verifier_sound` (+ `chainOk_sound`) : tout `r` accepté par `verifier` satisfait `PathFrom`.

Axiomes (exécution historique) : uniquement `propext`, `Classical.choice`,
`Quot.sound` sur les 12 théorèmes contrôlés ; aucun `sorryAx`. Aucune
déclaration `axiom`, `unsafe`, `native_decide`, `@[extern]`, `noncomputable`
ou `partial` relevée statiquement en phase 1.

### 2.2 Testé (empirique, sans valeur de preuve)

- 92 tests unitaires (relancés en phase 1 avec `python -B` : **OK**, 1,8 s) :
  normalisation, chargement, transitions, chemins, comparaison à l'oracle sur
  petits dictionnaires aléatoires à graines fixes, cas limites, garde-fou
  `verifier_suite`, non-régression du contre-exemple v1.
- `tests/reference_oracle.py` : réimplémentation indépendante des transitions
  et recherche exhaustive de tous les chemins simples (DFS, sans mémoïsation).
- `tests/crosscheck_real_dict.py` : DP vs force brute sur le vrai dictionnaire
  (longueurs 4–6 exhaustives, échantillons 7–8). **Limite** : la force brute
  réutilise `Jeu.successeurs` — l'indépendance porte sur la stratégie de
  recherche, pas sur la génération des transitions (mode de défaillance commun).
  Budget de 20 M de nœuds : un dépassement est seulement signalé, le script
  sort avec code 0 si aucune divergence n'est observée malgré tout.
- `tests/scan_all_words.py` : admissibilité (pas l'optimalité) sur les
  85 574 départs ; résultat historique consigné dans la doc, non relancé en phase 1.
- `tools/compare_lean.py` : 18 mots + longueurs 2–4 + échantillon, aucune
  divergence (historique ; le binaire a été supprimé avec `.lake/`, donc
  non relançable en l'état).
- Contre-exemple v1 (`abac` → 3 mots au lieu de 4) : recherche aléatoire +
  structurée avec énumération exhaustive propre à `find_counterexample_v1.py`.

### 2.3 Supposé / argument papier (non machine-vérifié)

- **Exactitude de la DP Python** : l'état `(mot, visités dans sa classe)`
  suffit parce qu'une suppression diminue strictement la longueur (un mot
  visité à longueur supérieure ne peut réapparaître) et qu'une interversion
  reste dans la classe d'anagrammes. Argument simple et sain, mais **non
  formalisé** ; `best` (Lean) garde l'ensemble complet des visités et ne
  mémoïse pas, donc la preuve Lean ne couvre pas cette réduction d'état.
- **Terminaison Python** : décroissance lexicographique
  `(longueur, |classe| − |visités|)` — argument papier ; récursion Python
  réelle (risque `RecursionError`, voir §3).
- **Préservation de l'optimum par clôture** (`tools/closure.py`) : vrai si la
  clôture est l'ensemble des mots atteignables, mais elle est calculée avec
  les successeurs Python eux-mêmes (circularité partielle des comparaisons).
- **Complexité** Python `Σ |C|·2^|C|` : ordre de grandeur argumenté, non prouvé.
- **Déterminisme Python** : tri des classes, ordre total de départage —
  argument de conception, non prouvé (R23).
- Propriétés structurelles du dictionnaire réel (fini, plus grosse classe
  d'anagrammes = 9, plus longue suite = 18) : vérifiées sur les données en
  phase 1 pour le dictionnaire (comptage/hash), **pas** des théorèmes.

### 2.4 Non vérifié / hors preuve

- Correspondance Python ↔ modèle Lean (R21) : **non couverte**. Aucun
  théorème ne relie `mots.py` à `Mots.best`.
- Normalisation Unicode et alphabet `a-z` (R1, R2, R4) : testées seulement.
- Variante `--strict` (R12), `--arbre` et ses budgets (R20), budgets en général.
- Unicité du tuple maximal : proposition papier dans la spécification,
  pas de théorème Lean séparé (conséquence facile de la trichotomie +
  domination double, mais non énoncée).
- I/O de `mots_verifie` : `loadDict` (découpage, `trimAscii`, insertion
  quadratique dans le `Finset`, ~12 min sur le dictionnaire complet),
  `parseArgs`, affichage — code non prouvé, seulement revérifié à l'exécution
  pour l'admissibilité (`verifier`), pas pour l'optimalité de la sortie affichée.
- Garde de domaine `|start| ≥ m` : présente en interface (Python et Lean),
  absente du modèle (voir lacune G2).
- Contenu linguistique du dictionnaire : choix éditorial (Lexique 3.83,
  fréquence ≥ 0,1/million), reconstruction sans somme de contrôle de la source.

## 3. Lacunes de certification identifiées

- **G1 — Périmètre.** `sitegrab/` (réseau, upload, dépendances `httpx`,
  `beautifulsoup4`, `lxml`, `warcio`, `click`, `rich` sans bornes supérieures,
  aucun test) et `archive/` (programme incorrect conservé pour audit) sont
  suivis dans le même dépôt. Sans exclusion explicite, « le logiciel certifié »
  est ambigu. `sitegrab` lit ses identifiants Internet Archive dans
  l'environnement (aucun secret réel trouvé dans les fichiers suivis).
- **G2 — Domaine.** La spécification (§5.1, cond. 5) exige `|p_i| ≥ m` pour
  tout `i`, y compris le départ, et restreint le domaine à `|s| ≥ m`.
  `PathFrom`/`Reach` n'imposent rien sur `|start|` : l'ensemble admissible
  Lean est strictement plus grand. L'équivalence sous `|start| ≥ m` n'est pas
  un théorème. Les gardes existent dans les deux `main` (code IO non prouvé).
- **G3 — Alphabet.** La spécification raisonne sur `Σ = {a..z}` ;
  `Word = List Char` sans restriction. Les théorèmes valent pour tout `Char`
  (plus forts), mais le pont « les résultats préservent `Σ*` » (fermeture de
  `Step`/`delAt`/`swp` dans `Σ*`, ordre lexicographique Lean = ordre spécifié
  sur `a..z`) n'est pas formalisé.
- **G4 — Normalisation.** `ν` (minuscules → NFD → retrait `Mn` → échec si hors
  `Σ`) n'est pas le comportement littéral de `normaliser` Python, qui ne fait
  pas échouer mais laisse le rejet à `isascii()/isalpha()` dans `main` /
  `charger_dictionnaire` ; le chargement court-circuite la normalisation pour
  les entrées déjà ASCII. Dépendance à la version Unicode de Python
  (3.10.11 → Unicode 13.0.0, constaté en phase 1) non épinglée dans le code.
- **G5 — Chargeurs de dictionnaire divergents.** Python filtre
  (`len ≥ m`, `a-z`, normalisation, `errors="replace"` silencieux) ; Lean
  `loadDict` se contente de `trimAscii` + `toList` (majuscules/accents/espaces
  internes conservés comme `Char` distincts). La comparaison Lean/Python
  n'est valide que sous la précondition « fichier déjà normalisé »
  (clôtures), jamais énoncée comme contrat vérifié.
- **G6 — Recherche de dictionnaire Python.** `trouver_dico` dépend du répertoire
  courant et de noms alternatifs (`words.txt`, `dico.txt`) : la reproductibilité
  d'une exécution dépend de l'environnement, pas seulement des arguments.
- **G7 — Codes de sortie et cas limites CLI.** Hors domaine → code 0 (Python
  et Lean) ; mot vide / `--min < 1` → `sys.exit(message)` = 1 ; erreurs
  argparse → 2 ; échec du garde-fou → 2 (Python) / 3 (Lean). `--plafond`
  négatif ou nul non testé ; `--dico` sans valeur côté Lean tombe dans la
  branche « mot » de `parseArgs`. Aucune spécification d'interface vérifiée.
- **G8 — Récursion Python bornée par l'interpréteur.** La profondeur de
  `_meilleure` égale la longueur du chemin ; un dictionnaire forgé avec une
  chaîne > ~1000 maillons provoque `RecursionError` (non géré, non spécifié).
  Sur le dictionnaire fourni la plus longue suite fait 18 mots (historique).
- **G9 — `best` Lean exponentiel sans mémoïsation.** Correction prouvée,
  mais aucun coût borné prouvé ; explosion combinatoire possible sur les
  dictionnaires adverses (grosses classes d'anagrammes). Idem Python
  (`Σ|C|·2^|C|`) : l'exactitude sans budget se paie en absence de borne de
  ressources — le domaine certifiable doit borner la taille des classes ou
  accepter un runtime non borné.
- **G10 — Mode de défaillance commun des auto-contrôles.** `verifier_suite`
  (Python) et, partiellement, `crosscheck_real_dict.py` réutilisent la
  génération de successeurs de l'implémentation testée. Un bug de transition
  peut donc passer le garde-fou. Seuls l'oracle `tests/` et `stepB` (Lean)
  sont des transitions indépendantes.
- **G11 — Absence d'automatisation.** Pas de CI (`.github/` absent), pas de
  `LICENSE`. Le contrôle d'axiomes et les exemples Lean sont manuels ;
  `lake build` réussirait avec un `sorry` ajouté (simple warning) si personne
  ne lance `Axioms.lean`. `Reference.lean` affiche sans asserter.
- **G12 — Reproductibilité Lean dégradée.** Pins présents
  (`lean-toolchain` v4.36.0, Mathlib v4.36.0 / rev `fc4f59e…` dans
  `lake-manifest.json`), mais cache supprimé : une reconstruction exige
  `lake exe cache get` (réseau, plusieurs Go) ou un build complet de Mathlib.
  La chaîne de confiance inclut en outre le compilateur Lean, le runtime et
  la génération de code natif (hors preuve, assumé dans `docs/trust-boundary.md`).
- **G13 — Décisions humaines en attente.** La spécification n'est pas validée
  humainement : direction exacte du départage lexicographique D4 (« plus
  petit tuple » est une *interprétation*), alphabet du départ, `|s| = m`,
  validation de `--min`, ligatures, sémantique de `--arbre`
  (`docs/audit.md` §6, `docs/specification.md` §7–8). Certifier contre une
  spécification non confirmée certifierait la mauvaise cible en cas de relecture.
- **G14 — Documentation partiellement datée.** Le tableau R1–R24 est globalement
  fidèle, mais R19 parle encore de la mémoïsation v1 alors que le Python actuel
  utilise l'état `(mot, classe-visitée)` et que `best` ne mémoïse pas ;
  plusieurs résultats chiffrés (706 s de chargement complet, balayage 1,4 s)
  sont des mesures historiques non rejouées en phase 1.

## 4. Détails d'audit par composant

### 4.1 Lean — modèle et preuves

Lecture intégrale faite. Points saillants :

- `swp` utilise `getD … 'a'` hors bornes, mais `IntOp`/`isSwp` restent dans
  les bornes et `isSwp_iff`/`stepB_iff` ferment l'équivalence : sain.
- `successors` (Finset filtré, `Basic`) n'est pas utilisé par l'algorithme ;
  `successorsL` (engendrés + filtre `stepB`) l'est, avec exactitude prouvée
  dans les deux sens. Les doublons dans `candidates` n'affectent que le coût.
- `optimal` instancie exactement le carburant de `Main` :
  `(insert start D).card − 1`. La preuve de suffisance du carburant passe par
  `best_dominates` (cas `fuel = 0` avec continuation impossible par cardinalité).
- `pick` décide `Better b a` : instance `Decidable` de l'ordre lex sur
  `List Word` ; les axiomes standard en découlent (`Classical.choice`
  quelque part dans la chaîne Mathlib — déclaré et borné par `Axioms.lean`).
- `verifier_sound` n'utilise pas l'hypothèse `_hall` (appartenance/longueurs) :
  `chainOk` + `stepB` suffisent à conclure `PathFrom`. Pas un défaut, mais le
  contrôleur teste plus que sa preuve n'exploite.
- Aucun théorème d'unicité nommé, aucun lemme de fermeture dans `Σ*`,
  aucun lemme d'équivalence lex Lean ↔ lex spécification, aucune formalisation
  de `ν`, de `--strict`, ni de la garde de domaine (G2/G3).

### 4.2 `mots_verifie` (`Main.lean`) et `Check.lean`

- Moteur = exactement `Mots.best` appelé avec le carburant de `optimal` ;
  suite revérifiée par `verifier` avant affichage (exit 3 si rejet).
- Surface non prouvée : lecture fichier, `trimAscii` (ne supprime que
  l'ASCII), pas de normalisation ni de filtre `a-z`, arguments, affichage,
  mesure de temps. Fichier absent → exception IO non interceptée.
- `Check.lean` : `m = 2` codé en dur, aucun appel à `verifier`, chemin de
  dictionnaire construit à partir de l'argument mot (confiance locale).

### 4.3 Python (`mots.py`)

- Normalisation : `strip().lower()` puis NFD sans `Mn` (voir G4) ;
  `charger_dictionnaire` filtre ensuite `len ≥ m`, ASCII, alphabétique —
  donc `a-z` après `lower()`, aux cas limites Unicode près (ex. `İ`).
- Transitions : suppression par énumération d'indices avec déduplication ;
  interversion par balayage de la classe d'anagrammes + `_est_transposition`
  (exactement deux positions différentes, croisées) — argument sain.
  L'optimisation « classe seulement » repose sur la conservation du
  multiensemble par transposition (vrai, non formalisé côté Python).
- DP : état `(mot, frozenset(vus))`, reset du visited après suppression
  (voir §2.3). Mémoïsation persistante entre appels sur une même instance.
- `--arbre` : plafond d'affichage (50) + budget de nœuds (200 000) ;
  troncature explicitement signalée (`tronque`). Le calcul d'optimum n'est
  jamais plafonné.
- `verifier_suite` : contrôle défensif à l'affichage, mais non indépendant
  (G10) et ne revérifie ni `|depart| ≥ m` ni l'optimalité.
- Aucune dépendance externe (stdlib uniquement), Python 3.10.11 constaté.

### 4.4 Données

- `mots_fr.txt` : 85 574 lignes uniques, triées, `a-z`, longueur ≥ 2,
  longueur max 21, plus grosse classe d'anagrammes 9 — **revérifiés en phase 1** ;
  SHA-256 `910e5e38…77beb` conforme à la documentation.
- Reconstruction (`tools/build_dictionnaire.py`) : filtres conformes à D5,
  mais l'URL Lexique n'est pas épinglée par somme de contrôle ; la
  reproductibilité repose sur la stabilité du fichier amont + le SHA documenté.
- `lean/clotures/*.txt` et `lean/exemples/*.txt` : présents et suivis.

### 4.5 Tests

Couverture réelle : transitions, chemins, optimalité petit domaine contre
oracle, randomisation reproductible (graines 0–4), vrai dictionnaire en
admissibilité seule, contre-exemple v1. Angles morts : CLI de bout en bout
(codes de sortie, `--arbre`, `--plafond`), `trouver_dico`, profondeur de
récursion, dictionnaires adverses (grosses classes), `parseArgs` Lean,
déterminisme inter-exécutions, et toute la surface IO de `mots_verifie`.
Aucun framework de génération aléatoire au-delà de `random` seedé.

## 5. Cohérence de la documentation existante

- `docs/trust-boundary.md` est **fidèle** à l'état audité (Niveau A atteint,
  Niveau B partiel limité au cœur de recherche + contrôleur prouvé,
  Niveau C absent) — y compris après l'ajout de `Verify.lean`.
- `docs/specification.md` (R1–R24) : honnête sur les statuts, mais R19 est
  datée (G14) et le document se déclare lui-même non validé humainement (G13).
- `docs/lean.md` : substantiellement exact ; les mesures chiffrées sont
  historiques.
- `docs/audit.md` + `docs/algorithm-analysis.md` : audits de la v1,
  toujours utiles comme justification du contre-exemple ; leurs décisions
  ouvertes (§6 d'`audit.md`) recouvrent G13.
- `README.md` : les affirmations vérifiables en phase 1 (cardinalité du
  dictionnaire, SHA, classe max 9, 92 tests) sont exactes.

## 6. Recherches de risque (phase 1)

- Lean : aucun `sorry`, `admit`, `axiom` déclaré, `unsafe`, `native_decide`,
  `@[extern]`, `noncomputable`, `partial`, `set_option` dans les sources du
  projet (seules occurrences : commentaires et le constructeur `Reach.stop`).
- TODO/FIXME/XXX : aucun, dans le code comme dans les docs.
- Python : stdlib uniquement dans le périmètre mot-zoom ; `urllib` seulement
  dans `build_dictionnaire.py --telecharger`.
- Secrets : aucun identifiant réel dans les fichiers suivis ; `sitegrab`
  lit `IA_S3_ACCESS`/`IA_S3_SECRET` dans l'environnement (patterns confirmés).
- Artefacts : `.gitignore` exclut `.lake/`, `.venv/`, `__pycache__`,
  `*.egg-info` — conforme ; `.venv/` de `sitegrab` présent sur disque, non suivi.

## 7. Commandes exécutées en phase 1 et résultats

| Commande | Résultat |
|---|---|
| `git status` / `git log --oneline` / `git remote -v` / `git ls-files` | Arbre propre ; 1 commit `608e446` (auteur `ma1tr`) ; poussé sur `origin` GitHub ; 52 fichiers suivis |
| Lecture intégrale (`mots.py`, `tools/`, `tests/`, `lean/**/*.lean`, `docs/`) | Voir §1–§5 |
| Recherches `sorry/unsafe/axiom/…`, imports, secrets, TODO (§6) | Aucun élément prohibé ni secret réel |
| `python -B -m unittest discover -s tests` | **92 tests OK** (1,8 s) |
| `python -B mots.py chien` | Suite conforme à l'exemple documenté (7 mots, fin « en ») |
| Python/Unicode : `python --version`, `unicodedata.unidata_version` | 3.10.11 / Unicode 13.0.0 |
| `lean --version`, `lake --version`, `elan toolchain list` (dans `lean/`) | Lean 4.36.0, Lake 5.0.0, toolchain v4.36.0 installée |
| Hash + propriétés de `mots_fr.txt` (script Python en lecture seule) | SHA conforme ; 85 574 mots uniques triés `a-z` ; classe max 9 |
| `lake build`, `Axioms.lean`, `compare_lean.py`, `scan_all_words.py`, `crosscheck_real_dict.py` | **Non exécutés** : `.lake/` supprimé (demande utilisateur) ; les relancer reconstruit ~7 Go d'artefacts. Résultats antérieurs consignés en §2.1–2.2, à re-vérifier en phase 4 |

Aucune écriture effectuée hors le présent rapport (`python -B` : pas de
`__pycache__` nouveau ; arbre Git toujours propre après les commandes).

## 8. Conclusion de phase 1 — verdict et ordre recommandé

**Verdict.** Le dépôt contient une preuve Lean sérieuse et complète **d'un
algorithme de référence** (`best` : correction, optimalité D4, longueur
maximale, terminaison par construction), un contrôleur d'admissibilité prouvé,
un exécutable natif dont le moteur est ce code prouvé, et un programme Python
exact *argumenté* et abondamment testé — mais **pas** une certification du
logiciel exécuté : la correspondance Python ↔ modèle, la normalisation,
l'alphabet, le domaine, les interfaces et la réduction d'état de la DP
restent hors preuve, la spécification attend une validation humaine, et le
périmètre du dépôt mélange deux autres logiciels (`sitegrab`, `archive`).

**Lacunes à combler, dans l'ordre de la mission :** G1 (périmètre) et G13
(validation humaine de la spécification) d'abord — ce sont des décisions, pas
du code ; puis phase 3 (spécification de référence figée, incluant domaine,
alphabet, ordre lex, interfaces et codes de sortie) ; phase 4 (re-vérification
fraîche des preuves sur cache reconstruit, avec contrôle d'axiomes câblé) ;
phase 5 (architecture de liaison : soit preuve de correspondance Python ↔
modèle pour la DP et les chargeurs, soit bascule de l'implémentation livrée
sur le moteur prouvé avec I/O durcies et contrats explicites) ; phases 6–9
(théorèmes manquants listés en G2/G3/unicité, tests différentiels/génératifs
renforcés, CI anti-`sorry`) ; phases 10–11 (dossier de certification
reproductible, audit indépendant).

**Risque résiduel principal à ne jamais masquer :** présenter le Niveau A/B
partiel actuel comme une certification de `mots.py`. La documentation
existante évite cet écueil ; toute la suite de la mission doit continuer de
le faire.
