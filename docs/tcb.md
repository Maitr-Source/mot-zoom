# Trusted Computing Base (TCB) — inventaire (Mission 2, Phase 8)

> Inventaire des composants dont la défaillance (bug ou compromission)
> peut produire un **faux résultat présenté comme prouvé ou certifié**,
> sans détection. Complète `docs/trust-boundary.md` (prouvé / testé /
> supposé) par la liste des versions épinglées, des modes de défaillance
> et des atténuations existantes ou recommandées. Recensement revérifié
> le 2026-12-14 (Phase 8) ; aucune ligne ne prétend à une preuve.

## 1. La TCB dépend de l'affirmation

Il n'y a pas une TCB unique : elle croît avec la force de l'affirmation.

| Affirmation | TCB minimale requise |
|---|---|
| « `Mots.optimal` est vrai » (modèle) | §2.1 kernel Lean + §2.2 axiomes + interprétation humaine de la spécification (§2.9) |
| « `bestDP` = `best` » (algorithme DP) | idem (`bestDP_eq_best`) |
| « Le binaire `mots_verifie` calcule `best` » | + compilateur/runtimé Lean et compilateur C (§2.3), couche I/O de `Main.lean` (§2.4) |
| « `mots.py --certifie` affiche l'optimum » | + CPython (revérification/plomberie, fail-safe), identité du binaire trouvé (§2.5, §2.6) |
| « `mots.py` (défaut) affiche l'optimum » | **aucune preuve** : tout CPython + le code Python ; audit et tests seulement (§2.5) |
| « Le dictionnaire chargé est `D_2` annoncé » | + intégrité externe du fichier (SHA-256 jamais revérifié à l'exécution), source/provenance (§2.7) |
| « La CI a vérifié le dossier » | + GitHub Actions, elan, cache Mathlib (§2.8) ; run n°1 observé (échec d'environnement diagnostiqué), run post-épinglage consigné en Phase 9 |

## 2. Inventaire

### 2.1 Kernel Lean et chaîne de preuve

| Élément | Version / épingle (revérifiée 2026-12-14) |
|---|---|
| Lean | 4.36.0, commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9` (`lean --version` local : `x86_64-w64-windows-gnu`) ; épinglé par `lean/lean-toolchain` (`leanprover/lean4:v4.36.0`) |
| Lake | 5.0.0 (`5.0.0-src+611c117`) |
| Audit d'axiomes | `lean/Mots/Axioms.lean` : 55 contrôles directs (+2 dans `Main.lean` : lemme-pont Σ et `verifier_best_canonical`), porte automatisée `tools/check_axioms.py` — seuls `[propext, Classical.choice, Quot.sound]` (ou sous-ensembles), aucun `sorryAx`, aucun `Lean.ofReduceBool` (audit contradictoire des preuves, 2026-12-14 ; complétude du vérificateur ajoutée ensuite, Phase 2 du plan de bout en bout) |

- **Rôle TCB :** le kernel est le vérificateur final des preuves ; un bug
  du kernel (ou du système de types) peut accepter une preuve fausse —
  défaillance **silencieuse**, risque accepté et standard pour tout
  développement Lean.
- **Atténuations :** `native_decide` absent du dépôt (grep Phase 8 :
  seules occurrences en commentaires) ; `decide` uniquement sur les trois
  petits exemples de `Mots/Reference.lean` (par `decide`, réduction
  noyau ; leurs axiomes sont imprimés depuis l'audit des preuves) ; la CI échoue si `sorryAx` apparaît.
- **Résidu :** `lean-toolchain` sélectionne la version via elan mais ne
  garantit pas le binaire installé ; aucune vérification de hash de la
  distribution Lean n'est faite dans le dépôt.

### 2.2 Axiomes logiques

`propext`, `Classical.choice`, `Quot.sound` : axiomes constitutifs de
Lean/Mathlib. Leur cohérence est **supposée** (fondement mathématique
standard). Aucun axiome ajouté par le projet (grep `axiom` : aucun).

### 2.3 Compilateur et bibliothèque Mathlib

| Élément | Version / épingle |
|---|---|
| Mathlib | `v4.36.0`, révision `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` (`lakefile.lean` + `lake-manifest.json`) |
| Dépendances transitives épinglées (manifeste) | batteries `b4b25a3886a1…`, Qq `ff055a2fcc83…`, aesop `66ff77cf0c4c…`, proofwidgets `2f0f3520daea…`, plausible `054b228ce0ac…`, LeanSearchClient `4fb58e749ef3…`, importGraph `8370c640afcd…`, Cli `50810f72af76…` |
| Dépendance effective | `Mots/Basic.lean` fait `import Mathlib` : toute la bibliothèque est compilée/importée, mais seuls les résultats effectivement utilisés entrent dans les preuves |

- **Chaîne de compilation native (pour `mots_verifie`) :** codegen
  Lean → C → compilateur C de l'environnement (toolchain GNU locale sur
  Windows ; gcc sur les runners CI). Un bug de cette chaîne peut faire
  exécuter au binaire un programme différent de `Mots.best` — défaillance
  potentiellement **silencieuse** pour un usage direct du binaire seul.
- **Atténuation (chemin `--certifie`) :** revérification `verifier_suite`
  + exigence d'égalité stricte avec la DP Python ; un résultat faux
  différent de la DP est rejeté (code 3). Reste supposé que DP et
  revérification Python ne sont pas fausses de la même façon (§2.5).
- **Cache Mathlib :** localement `.lake` déjà construit ; en CI,
  `lake exe cache get` **télécharge des `.olean` précompilés** depuis le
  canal de distribution Mathlib au lieu de reconstruire depuis les
  sources. La confiance se déplace alors vers les producteurs du cache
  et le transport (HTTPS). Un `sorry` introduit dans une dépendance
  utilisée serait visible dans `#print axioms` (`sorryAx`) — il n'y est
  pas. **Décision (Phase 9) :** cache conservé — reconstruire Mathlib
  `v4.36.0` depuis les sources dépasse le timeout de 60 min du job CI
  (le seul build avec cache a pris ~13,5 min sur le run n°1) ; le
  risque est accepté et borné par le contrôle d'axiomes en CI.
  Une reconstruction depuis les sources reste la voie pour fermer
  entièrement cette surface, hors contraintes CI actuelles.

### 2.4 Couche I/O de `lean/Main.lean` (non prouvée)

Lecture du dictionnaire (`loadDict`/`parseDict`), analyse des arguments,
affichage : **testées, pas prouvées** (contrats et tests Phase 6,
`docs/interfaces-rapport.md`). Le prédicat `a-z` exécutable est prouvé
égal au prédicat formalisé (`isSigmaWord_eq_isSigmaWordB`). Depuis le
plan de bout en bout (Phase 2, premier livrable) :
`verifier_complete` + `verifier_best_canonical` prouvent que le
contrôle interne **ne peut pas** échouer sur la suite du moteur au
carburant canonique — le code 3 est prouvé mort sur ce chemin (hors
incidents IO). Restent non prouvés : extraction `runPure`,
`parseArgs_spec`, décodage UTF-8 du contenu lu.
Défaillances typiques : bruyantes (codes 2/3) ; divergence de chargeurs
documentée (Python normalise, Lean exclut) et fail-safe en mode
`--certifie`. Divergence supplémentaire épinglée en Phase 10 : sur un
dictionnaire aux octets UTF-8 invalides, Python filtre ligne par ligne
alors que le moteur rejette le fichier entier (code 2, donc code 3 en
`--certifie`) — sens sûr (`docs/audit-mission2-phase10.md` §4). C'est la plus grande surface de code du chemin certifié
restant hors preuve, mais elle est courte et testée des deux CLI.

### 2.5 CPython et bibliothèque standard

| Élément | Version |
|---|---|
| Python local | 3.10.11 (`[MSC v.1929 64 bit (AMD64)]`), Unicode 13.0.0 — revérifiés en Phase 8 |
| Python CI | 3.12 (Unicode 15.0.0) — voir §2.8 |
| Modules stdlib utilisés par `mots.py` | `argparse, pathlib, re, shutil, subprocess, sys, threading, unicodedata` (aucune dépendance tierce) |

- **Chemin par défaut :** fait foi pour l'optimalité affichée ; CPython
  entier est alors dans la TCB au sens « aucun résultat ne peut être
  présenté comme prouvé ». C'est le Niveau A assumé
  (`docs/trust-boundary.md` §3).
- **Normalisation `ν` :** dépend de `unicodedata` (NFD, catégorie `Mn`,
  casse) ; un bug ou un changement de données Unicode entre 13.0.0
  (local) et 15.0.0 (CI) affecterait les caractères concernés — les
  caractères `a-z`/`Mn` courants sont stables entre ces versions, et le
  comportement est gardé par tests (Phase 5 : garde de version), jamais
  prouvé comme comportement CPython.
- **Chemin `--certifie` :** CPython reste dans la TCB (plomberie de
  délégation : lancement du moteur, parsing de sa sortie numérotée,
  `verifier_suite`, égalité à la DP), mais en mode **fail-safe** : un bug
  de la DP ou du parsing bloque (code 3) au lieu de certifier faux. Un
  faux « certifié » exigerait des bugs corrélés de la revérification et
  de la DP, ou un moteur substitué (§2.6).

### 2.6 Système d'exploitation, fichiers et identité des exécutables

- **Environnement local observé :** Windows 10 (build 26300), x86_64.
- **Recherche du moteur (`--certifie`) :** `--moteur` explicite, sinon
  `lean/.lake/build/bin/mots_verifie[.exe]` à côté du script, sinon
  `shutil.which` sur le `PATH`. **L'identité du binaire n'est authentifiée
  par aucun hash ni signature par défaut** : un `mots_verifie` substitué
  (PATH
  détourné, binaire remplacé) fait partie de la TCB du chemin certifié.
  Atténuation désormais disponible (Phase 3 du plan, optionnelle) :
  `--moteur-sha256 HEX` vérifie le SHA-256 du binaire choisi **avant**
  exécution (divergence → code 2) ; les valeurs épinglées viennent du
  manifeste (`tools/release_manifest.py`). Atténuation partielle
  historique : la sortie substituée doit encore passer
  `verifier_suite` **et** égaler la DP Python. Pour une affirmation
  maximale, utiliser `--moteur` avec un binaire construit localement
  **et** son SHA-256 épinglé.
- **Fichiers :** lecture du dictionnaire avec erreurs `OSError` →
  code 2 (Phase 2) ; encodage explicite côté Python. Un fichier modifié
  entre la vérification d'intégrité et l'exécution (TOCTOU) n'est pas
  détecté à l'exécution — les programmes ne revérifient pas le SHA-256.
- **Stdout fermé** (`| head`) : exception runtime des deux côtés, hors
  contrat 0/2/3, mode **bruyant** (aucun faux résultat).
- **Matériel :** RAM/UC supposés corrects (risque standard, non traité).

### 2.7 Dictionnaire et source des données

| Élément | Valeur |
|---|---|
| Produit | `mots_fr.txt`, SHA-256 `910e5e381b81ea272286a0c7c9101e48dcfa85190ac1ff308397f00231b77beb`, 85 574 mots uniques triés `a-z`, longueurs 2–21 |
| Source | `https://www.lexique.org/databases/Lexique383/Lexique383.tsv` (Lexique 3.83, 25 850 780 octets), lue par `tools/build_dictionnaire.py` via `urllib`, épinglée par SHA-256 `637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b` (contrôle par défaut du script avant reconstruction ; reconstruction bit-identique vérifiée le 2026-12-15) |
| Filtre documenté | fréquence ≥ 0,1/million, entrées non capitalisées (décision éditoriale) |

- **TCB :** le script de construction et la vérification externe du
  SHA-256 du produit. La source est épinglée par hash et contrôlée par
  défaut avant reconstruction (un fichier différent du dépôt source est
  refusé) ; reste supposé que la valeur épinglée correspond bien au TSV
  authentique de Lexique 3.83 (constat de reconstruction du 2026-12-15).
  Si le fichier
  chargé n'est pas `D_2`, les programmes résolvent fidèlement le
  problème pour **ce** dictionnaire : l'optimalité modèle reste vraie,
  l'affirmation « sur `D_2` » devient fausse.
- **Atténuation :** hash du produit figé + test d'intégrité ;
  reconstruction depuis la source épinglée redonnant le produit à
  l'identique (vérifiée, `tests/test_build_dictionnaire.py` pour le
  mécanisme d'épinglage).
- **Hors preuve :** la valeur linguistique du contenu (mots manquants,
  formes limites) — cf. `docs/trust-boundary.md` §5.

### 2.8 Chaîne CI / GitHub (surface non observée)

Fichier : `.github/workflows/certification.yml`.

| Élément | Épingle actuelle (Phase 9) | Risque |
|---|---|---|
| `actions/checkout@11bd7190…` (v4.2.2), `actions/setup-python@0b93645e…` (v5.3.0) | épinglées par **SHA de commit** (commentaires de version) | résidu : disponibilité du SHA ; risque flottant fermé |
| Runner | `ubuntu-24.04` épinglé (plus de `ubuntu-latest`) | image patchée par GitHub au cours du temps, hors contrôle du dépôt |
| Python CI | `3.12.7` exact dans les deux jobs (Unicode 15.0.0) | distribution setup-python supposée |
| elan | script téléchargé à la révision `a39a93da…` puis **SHA-256 vérifié** (`4e745b03…`) avant exécution | fermé côté script ; le binaire elan/toolchain reste distribué par les canaux amont |
| Cache Mathlib | `lake exe cache get` **conservé** (décision Phase 9 : reconstruction depuis les sources > timeout 60 min) | voir §2.3 ; couvert partiellement par le contrôle d'axiomes |
| Toolchain Lean | `leanprover/lean4:v4.36.0` via elan | version épinglée ✔, canal de distribution supposé |

- **Statut d'observation :** une exécution réelle a été observée via
  l'API GitHub publique — run n°1 (`49222656749`, commit `789f9b6`,
  2026-12-14) : job `python` **success** ; job `lean` : installation
  elan, cache, `lake build`, contrôle d'axiomes et exemples de
  référence **success**, puis échec < 1 s sur l'étape de comparaison
  (diagnostic initial « `python` absent » **corrigé** au run n°2 :
  la vraie cause, commune aux deux runs, est le nom d'exécutable codé
  en dur `mots_verifie.exe` dans `tools/compare_lean.py`, inexistant
  sous Linux — corrigé par un nom dépendant de la plateforme).
  Run n°2 (`49266991430`, commit `4bf41c7`, 2026-12-14, workflow
  épinglé) : job `python` **success** complet ; job `lean` : épinglage
  elan (SHA-256), cache, build, axiomes, exemples **success**, échec
  instantané à la même étape de comparaison (cause ci-dessus). Le push
  des commits de la Mission 2 a été fait par l'utilisateur entre les
  Phases 9 et 10 ; le run n°3 (post-correctif) reste à observer après
  le prochain push. Le verdict sera consigné dans
  `CERTIFICATION.md`.

### 2.9 Spécification et interprétation humaine

`docs/specification.md` §10 est la spécification figée (D4, domaine,
codes de sortie) ; sa **validation humaine est encore en attente**
(`docs/trust-boundary.md` §1). Toute la chaîne prouve la conformité au
modèle Lean de cette spécification ; si l'interprétation des règles du
jeu diffère de l'intention, les preuves portent sur le mauvais énoncé.
Les tests et l'oracle partagent cette même interprétation (mode de
défaillance commun possible entre oracle, DP et modèle).

### 2.10 Explicitement hors TCB (preuves/claims)

- **Tests et oracle** (`tests/…`) : leur bug ne peut pas rendre une
  preuve fausse ; ils ne sont dans la TCB que pour l'affirmation
  empirique du Niveau A (un bug commun oracle/DP masquerait une
  divergence).
- **`sitegrab/`** (autre projet ; `click`, `rich`, `httpx`) et
  **`archive/`** (historique, dont `mots_v1.py` réfuté) : hors périmètre
  certifié.
- **Licence :** absente du dépôt (aucun `LICENSE` au 2026-12-14) ;
  question de droits, pas de correction. Point ouvert repris de l'audit
  final, hors Phase 8 technique.
- **Git/GitHub comme canal de distribution :** aucun commit signé
  constaté ; l'intégrité du code reçu dépend du canal (SSH
  `git@github.com:Maitr-Source/mot-zoom.git`). Mentionné pour
  exhaustivité, sans traitement dans cette mission.

## 3. Synthèse des résidus principaux

1. **Kernel/compilateur Lean** — risque standard, accepté ; atténué par
   l'audit d'axiomes revérifié et l'absence de `native_decide`.
2. **Identité du binaire moteur** (épinglage SHA-256 désormais
   disponible via `--moteur-sha256`, non imposé par défaut) et
   **couche I/O** de `Main.lean` — surface courte, testée, fail-safe
   côté `--certifie` ; le code 3 moteur est désormais prouvé
   inatteignable au carburant canonique.
3. **CPython des deux versions** (3.10.11/Unicode 13.0.0 local,
   3.12/15.0.0 CI) pour la normalisation et le chemin par défaut.
4. **Intégrité de `D_2` jamais revérifiée à l'exécution** — garantie
   externe (SHA-256 + test), provenance linguistique non prouvée.
5. **Chaîne CI** — épinglage par SHA/version/révision+hash fermé en
   Phase 9 ; restent le cache Mathlib téléchargé (décision documentée),
   l'image runner patchée par GitHub, et les distributions binaires
   amont (elan/toolchain, Python).
6. **Validation humaine de la spécification** toujours en attente :
   racine interprétative de toute la chaîne.

La TCB du chemin `--certifie` est ainsi strictement plus petite que
« tout CPython » (architecture Phase 4), principalement le kernel/la
compilation Lean, une courte couche I/O testée, la plomberie de
délégation fail-safe, et l'identité du binaire.
