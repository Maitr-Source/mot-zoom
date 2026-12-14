# CERTIFICATION — mot-zoom (document central, mission 2026-12-14)

> Ce document est mis à jour à la fin de chaque phase. Chaque affirmation y
> renvoie à un théorème Lean, un résultat de compilation ou un test
> explicitement identifié. « Prouvé » = théorème machine-vérifié sur le
> modèle Lean ; « testé » = exécution vérifiée, sans valeur de preuve
> universelle. Voir aussi `docs/certification.md` (dossier de la mission
> précédente), `docs/certification-matrix.md`, `docs/trust-boundary.md`.

## État général (au 2026-12-14, après Phase 2)

- **Algorithme certifié au niveau modèle** : `Mots.optimal`,
  `Mots.bestDP_eq_best`, `Mots.optimal_spec` — 57 contrôles directs
  d'axiomes (55 dans `lean/Mots/Axioms.lean` + 2 dans
  `lean/Main.lean`), axiomes `[propext, Classical.choice, Quot.sound]`
  uniquement, aucun `sorryAx` (audit contradictoire des preuves,
  2026-12-14 ; sortie archivée : `docs/audit-axiomes-sortie.txt`).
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
| Correspondance implémentation ↔ spécification établie | **chemin certifié établi en Phase 4** (`mots_verifie` + `mots.py --certifie`) ; chemin Python par défaut : testé/audité |
| Normalisation des données vérifiée | contrat `parseDict`/Σ prouvé (Phase 5) ; `ν` testée, Unicode épinglé avec garde |
| Interfaces et conversions vérifiées | audit complet + contrats + tests des deux CLI (Phase 6, `docs/interfaces-rapport.md`) |
| Intégrité du dictionnaire documentée | SHA-256 figé + test d'intégrité (Phase 5) ; source non épinglée |
| Absence d'hypothèses cachées | énoncés centraux relus en Phase 1 ; revue Phase 3 |
| Trusted Computing Base documentée | `docs/tcb.md` (inventaire Phase 8) + `docs/trust-boundary.md` |
| Compilation reproductible | épinglage CI fermé en Phase 9 (SHA actions, runner, Python 3.12.7, elan révision+hash) ; cache Mathlib conservé (décision documentée) ; exécutions GitHub observées via API (Phase 9) |
| Tests de non-régression réussis | 186 tests OK après enclenchement des phases 1–6 du plan de bout en bout |
| Audit contradictoire terminé | Phase 10 (`docs/audit-mission2-phase10.md`) : aucune anomalie critique |
| Aucune anomalie critique connue | confirmé par l'audit contradictoire Phase 10 (limites documentées) |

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

## Phase 3 — Consolidation de la spécification formelle

- **Objectif :** vérifier que la spécification Lean couvre domaine,
  opérations, validité, absence de répétitions, exhaustivité, fonction
  objectif, départage, cas limites, conditions d'échec et terminaison ;
  vérifier que `optimal`/`bestDP_eq_best` démontrent exactement les
  propriétés attendues, sans hypothèse excessive.
- **État initial (cartographie relue dans le code) :** opérations et
  validité (`Basic` : `Step`, `stepB_iff`, `Reach.nodup/length_ge`,
  `reach_iff_pathFrom`) ; exhaustivité (`Search` :
  `mem_successorsL_of_step`/`step_of_mem_successorsL` génération exacte
  dans les deux sens, `optimal.2` quantifie sur **tous** les chemins) ;
  objectif/départage (`Order` : `Better` = longueur, puis dernier mot,
  puis lexicographique — conforme à D4 relu ligne à ligne —,
  `better_trichotomy`, `Ge`) ; domaine/unicité/alphabet (`Spec`) ;
  terminaison structurelle par carburant, adéquation encapsulée dans
  `optimal`. **Trou relevé :** le comportement hors domaine et le
  dictionnaire vide n'étaient pas caractérisés par des théorèmes.
- **Hypothèses des théorèmes centraux (revérifiées) :** `optimal`,
  `bestDP_optimal`, `bestDP_eq_best` **sans aucune hypothèse**
  (∀ `D m start`) ; `optimal_spec` : `m ≤ |start|` seule ;
  `optimal_strict` : + `start ∈ D`. Le modèle est donc *plus général*
  que la spécification (il admet `m = 0`, `D` quelconque), pas
  artificiellement restreint.
- **Travaux réalisés :** 7 théorèmes ajoutés dans `lean/Mots/Spec.lean`
  (+`import Mots.DP`) : `step_length_le` (une transition ne fait jamais
  croître la longueur), `best_eq_self_of_no_successors`,
  `best_short_start` (∀ carburant), `best_short_start_canonical`,
  `bestDP_short_start_canonical` (via `bestDP_eq_best`),
  `pathFrom_short_start_eq` (`[start]` seul chemin du modèle hors
  domaine), `best_empty_dict`. Contrôle d'axiomes étendu à 30 théorèmes.
- **Fichiers modifiés :** `lean/Mots/Spec.lean`, `lean/Mots/Axioms.lean`
  (+7 `#print axioms`), `docs/lean.md`, `docs/certification.md`,
  `docs/trust-boundary.md`, ce fichier.
  **Théorèmes ajoutés :** les 7 ci-dessus. Aucun théorème existant modifié.
- **Commandes et résultats réels :**
  - `lake build Mots.Spec` → OK (après correction : le nom
    `List.eq_nil_iff_forall_notMem` n'existe pas dans ce Mathlib ;
    preuve restructurée par `cases` sur la liste des successeurs).
  - `lake build` → OK (18266 jobs) ; `lake build mots_verifie` → OK.
  - `lake env lean Mots/Axioms.lean` → **30 lignes**, chacune
    `[propext, Classical.choice, Quot.sound]` ; `sorryAx`/`ofReduceBool` : 0.
  - `lake env lean --run Mots/Reference.lean` → 3 exemples inchangés.
- **Anomalies détectées :** aucune dans les énoncés existants. Reste assumé :
  `[start]` hors domaine est un résultat du *modèle*, pas un `SpecPath` ;
  la garde CLI « hors domaine » demeure de l'interface testée.
- **Risques résiduels :** aucun nouveau `sorry`/axiome ; la couverture
  « terminaison » reste structurelle (définition par carburant) — aucune
  borne de complexité n'est revendiquée.
- **Décision :** Phase 3 terminée ; en attente de validation pour la Phase 4.

## Phase 4 — Correspondance entre l'algorithme prouvé et le logiciel exécuté

- **Objectif :** comparer honnêtement A (vérification directe de Python),
  B (moteur Lean certifié, Python en interface), C (Dafny) selon solidité,
  maintenance, performance, complexité, surface de confiance,
  reproductibilité ; choisir et mettre en œuvre l'architecture qui
  établit la correspondance code exécuté ↔ modèle vérifié.
  Étude complète : `docs/architecture-correspondance.md`.
- **État initial :** `mots_verifie` (moteur `best`) existait mais sans
  lien depuis `mots.py` ; correspondance Python = tests/audit (Niveau A).
- **Analyse :** A irréaliste (pas de sémantique CPython vérifiable
  raisonnable ; confiance déplacée, pas réduite). C écartée (double
  chaîne de preuve Lean+Dafny, correspondance finale interrompue au
  compilateur/runtime cible, outillage absent). **B retenue** :
  le programme exécuté *est* la fonction prouvée compilée — la
  correspondance moteur↔modèle est une identité.
- **Travaux réalisés :**
  - Choix du moteur Lean par mesure : `bestDP` essayé dans `Main.lean`
    puis écarté — natif : `amuserais` 8 609 ms (`bestDP`) contre
    4 598 ms (`best`) re-mesuré, résultats identiques. `bestDP` reste
    le miroir prouvé de l'algorithme Python ; `Main.lean` inchangé
    au final (aucun diff net sur ce fichier).
  - `mots.py --certifie` (+`--moteur`) : délègue au binaire
    `mots_verifie` sur le **dictionnaire complet** (aucune clôture
    Python dans la chaîne), revérifie la suite reçue
    (`verifier_suite`) et exige son égalité avec la DP Python.
    Codes : moteur absent → 2 ; échec moteur / suite inadmissible /
    désaccord → 3 (rien n'est alors présenté comme certifié) ;
    incompatible avec `--arbre` → 2. Propriété fail-safe : un bug de
    la DP Python peut bloquer le mode certifié, jamais produire une
    sortie certifiée fausse.
- **Fichiers modifiés :** `mots.py` (mode `--certifie`, helpers
  `_trouver_moteur`/`_executer_moteur_certifie`/`_sortir_echec_interne`),
  `tests/test_cli.py` (+7 tests), `docs/architecture-correspondance.md`
  (nouveau), `docs/specification.md` (§10.11), `docs/trust-boundary.md`,
  `docs/certification.md`, `README.md`, ce fichier.
  **Théorèmes modifiés :** aucun (30 théorèmes, inchangés).
- **Hypothèses utilisées :** chaîne de correspondance =
  `optimal`/`bestDP_optimal`/`bestDP_eq_best`/`verifier_sound` (prouvés)
  + compilation native Lean (TCB, Phase 8) + plomberie de délégation
  revérifiée (fail-safe ci-dessus). Le chemin Python par défaut reste
  explicitement non certifié au premier degré.
- **Commandes et résultats réels :**
  - Mesures natives (temps affichés par l'exécutable) : voir ci-dessus.
  - `python mots.py chien --dico lean/clotures/chien.txt --certifie`
    → chaîne certifiée affichée, code 0.
  - Nouveaux tests `TestCliCertifie` : parseur de sortie, moteur
    introuvable → 2, incompatibilité `--arbre` → 2, équivalence avec
    le vrai binaire (skip si absent), et en processus avec moteur
    simulé : désaccord → 3, suite inadmissible → 3, échec moteur → 3.
  - `python -B -m unittest discover -s tests` → **122 tests OK**.
  - `python -B tools/compare_lean.py` → aucune divergence (18 mots).
  - `lake build` / `lake build mots_verifie` → OK (inchangés).
- **Anomalies détectées :** aucune. Limite assumée : le mode certifié
  hérite du chargement quadratique du `Finset` (~12 min sur le
  dictionnaire complet) — mode de référence, pas le défaut rapide.
- **Risques résiduels :** confiance transférée au compilateur Lean,
  au runtime et à la couche I/O de `Main.lean` (inventaire Phase 8,
  contrats Phase 6). La DP Python reste exécutée par CPython dans le
  chemin par défaut, sans preuve machine.
- **Décision :** Phase 4 terminée ; en attente de validation pour la Phase 5.

## Phase 5 — Formalisation des traitements des données

- **Objectif :** définir précisément caractères acceptés, normalisation,
  accents, casse, invalides, version Unicode ; démontrer que la
  normalisation respecte la spécification dans la mesure du possible ;
  dictionnaire : source, intégrité par hash, format, parsing, doublons,
  corruption — en distinguant correction de l'algorithme et exactitude
  du contenu.
- **État initial :** `ν` testée sur les cas courants ; contrat de parsing
  décrit en prose ; intégrité du dictionnaire vérifiée manuellement
  (SHA-256) mais non gardée par test ; version Unicode documentée sans garde.
- **Travaux réalisés :**
  - **Lean (contrat d'entrée formalisé, `Mots/Spec.lean`)** : prédicat
    calculable `isSigmaWordB` + `isSigmaWordB_eq_true` (pendant de
    `Main.isSigmaWord`) ; `parseDict` (sélection `Σ` + longueur `≥ m`,
    doublons fusionnés par le `Finset`) + `mem_parseDict`,
    `parseDict_subset_sigma`, `parseDict_length_ge` ; corollaire groupé
    `optimal_spec_sigma` (domaine + Σ ⇒ `SpecPath` tout sur `Σ` et `≥ m`).
    `ν` elle-même (NFD/`Mn`/casse, données Unicode de l'interpréteur)
    n'est pas formalisable raisonnablement en Lean : statut « spécifiée
    précisément + testée », sans équivalent prouvé — assumé explicitement.
  - **Python (comportements figés par tests)** : séquence combinante
    équivaut à la précomposée ; `İ`→`i` ; `ß`/`ﬁ` non translittérés ;
    marques seules → vide ; CRLF et dernière ligne sans retour acceptés ;
    BOM en tête → première ligne exclue (assumé, dictionnaire fourni sans BOM) ;
    octets invalides → exclusion (déjà couvert) ; doublons fusionnés (déjà couvert).
  - **Version Unicode figée** : 13.0.0 (CPython 3.10.11 local) et 15.0.0
    (CPython 3.12 CI), garde par test `test_version_unicode_figee` —
    toute divergence future casse le test et exige une mise à jour documentée.
  - **Intégrité du dictionnaire** : nouveau `tests/test_dictionnaire_reel.py`
    (SHA-256 épinglé revérifié à chaque suite ; format : 85 574 lignes
    triées, uniques, `a-z`, longueur ≥ 2). Source : Lexique 3.83
    (`tools/build_dictionnaire.py`, URL documentée, **non épinglée par
    hash** — seul le produit est figé ; le contenu linguistique reste un
    choix éditorial, pas une propriété certifiée).
- **Fichiers modifiés :** `lean/Mots/Spec.lean` (+5 théorèmes/définitions),
  `lean/Mots/Axioms.lean` (33 théorèmes), `tests/test_normalisation.py`
  (+5 tests), `tests/test_dictionnaire_reel.py` (nouveau, 2 tests),
  `docs/specification.md` (§10.4–10.5 précisés), `docs/lean.md`,
  `docs/certification.md`, `docs/trust-boundary.md`, `README.md`, ce fichier.
  **Théorèmes ajoutés :** `isSigmaWordB_eq_true`, `mem_parseDict`,
  `parseDict_subset_sigma`, `parseDict_length_ge`, `optimal_spec_sigma`.
- **Hypothèses utilisées :** les deux chargeurs implémentent le contrat
  `parseDict` sur des lignes déjà normalisées (implémentations testées,
  Phase 6) ; `ν` = minuscules (`lower`) puis NFD puis retrait `Mn`, échec
  hors `Σ` — définitionnelle côté Python, dépendante des données Unicode.
- **Commandes et résultats réels :**
  - Sondes préalables : `İ`→`i`, combinant→base, marques seules→vide,
    `ß`/`ﬁ` non-ASCII, BOM→1re ligne exclue, CRLF/fin sans retour OK,
    Unicode locale 13.0.0.
  - `lake build` OK ; axiomes : **33 lignes**, `[propext, Classical.choice,
    Quot.sound]` (sauf `isSigmaWordB_eq_true` : sous-ensemble),
    `sorryAx`/`ofReduceBool` : 0.
  - `python -B -m unittest discover -s tests` → **131 tests OK**
    (122 + 5 normalisation + 2 chargeur + 2 intégrité).
- **Anomalies détectées :** aucune anomalie de code ; deux comportements
  auparavant implicites sont désormais figés et documentés (exclusion de
  la 1re ligne si BOM ; dépendance aux données Unicode épinglée avec garde).
- **Risques résiduels :** `ν` non prouvée (impossible raisonnablement) ;
  source Lexique non épinglée par hash ; un futur CPython/Unicode imposera
  une mise à jour documentée (le test de garde la rendra bruyante).
- **Décision :** Phase 5 terminée ; en attente de validation pour la Phase 6.

## Phase 6 — Certification des interfaces et des entrées-sorties

- **Objectif :** vérifier toute la chaîne d'exécution des deux CLI —
  parsing, conversions, validation, transmission au moteur, sérialisation,
  affichage, codes de retour, erreurs, encodage, environnements supportés ;
  formaliser lorsque possible, contrats précis + tests sinon.
  Rapport complet : `docs/interfaces-rapport.md`.
- **État initial :** contrats de codes alignés (0/2/3) mais **ordre des
  validations divergent** : `mots_verifie` sans argument ou hors domaine
  chargeait d'abord le dictionnaire (échec trompeur, ou ~12 min d'attente
  avec le dictionnaire par défaut) ; `--dico --min` consommait un drapeau
  comme nom de fichier côté Lean.
- **Travaux réalisés :**
  - **Précedence figée et alignée dans les deux CLI** (spécification
    §10.10 complétée) : validations pures sur arguments (mot absent,
    `--min < 1`, `--plafond < 0`, incompatibilités, hors `a-z` → 2 ; hors
    domaine → 0 signalé) **avant** tout accès au dictionnaire ; puis
    erreurs de dictionnaire (2), puis `--strict` (2). Conséquence assumée :
    mot hors domaine + dictionnaire manquant → 0 (avant : 2).
  - **`lean/Main.lean`** : mot absent → usage + code 2 immédiats ;
    contrôle hors-domaine avant `loadDict` ; garde `--dico` suivi d'un
    drapeau (`--` en préfixe) → erreur claire ; lemme
    `isSigmaWord_eq_isSigmaWordB` reliant le prédicat `a-z` exécutable
    au prédicat formalisé `Mots.isSigmaWordB` (prouvé par compilation).
  - **`mots.py`** : bloc hors-domaine déplacé avant la résolution/chargement
    du dictionnaire (aucune autre sémantique changée).
  - **Divergence chargeurs documentée** (inchangée, fail-safe en mode
    `--certifie`) : Python normalise les lignes (majuscules incluses),
    Lean exclut toute ligne hors `a-z`.
- **Fichiers modifiés :** `lean/Main.lean` (ordre des validations, garde
  `--dico`, lemme-pont, import `Mots.Spec`), `mots.py` (ordre hors-domaine),
  `tests/test_lean_cli.py` (nouveau, 12 tests), `tests/test_cli.py` (+4 tests),
  `docs/interfaces-rapport.md` (nouveau), `docs/specification.md` (§10.10),
  `docs/lean.md`, `docs/trust-boundary.md`, `docs/certification.md`,
  `README.md`, ce fichier. **Théorèmes ajoutés :** `isSigmaWord_eq_isSigmaWordB`
  (dans `Main.lean`, vérifié par le build ; hors liste d'axiomes qui
  couvre les modules `Mots.*`). Aucun théorème existant modifié.
- **Hypothèses utilisées :** contrat 0/2/3 figé (§10.10) ; format de sortie
  numéroté du moteur = contrat de sérialisation consommé par `--certifie`.
- **Commandes et résultats réels :**
  - Sondes avant correction : exe sans argument depuis un cwd sans
    dictionnaire → « illisible » trompeur ; `ab --min 3` + dico manquant
    → 2 au lieu de 0 ; `--dico --min 2` → message confus (tous code 2/erronés).
  - Sondes après correction : sans argument → usage, **2** immédiat ;
    hors domaine + dico manquant → **0** signalé (Python et Lean) ;
    `--dico --min` → erreur claire, 2.
  - `lake build mots_verifie` OK (lemme-pont inclus) ; `lake build` inchangé.
  - `python -B -m unittest discover -s tests` → **147 tests OK**
    (131 + 12 CLI Lean + 4 CLI Python).
- **Anomalies détectées :** les trois divergences ci-dessus, corrigées et
  verrouillées par tests. Limite documentée : écriture sur stdout fermé
  (`| head`) → exception runtime des deux côtés (pas de faux résultat) ;
  hors contrat 0/2/3, environnement console visé.
- **Risques résiduels :** parsing/affichage restent du code non prouvé
  (surface courte, testée) ; environnements supportés = ceux épinglés
  (CPython 3.10.11/3.12, Lean 4.36.0 natif Windows/Linux via CI).
- **Décision :** Phase 6 terminée ; en attente de validation pour la Phase 7.

## Mission 2 — Phase 7 : tests de propriétés et différentiel génératif

- **Objectif :** compléter la validation empirique par des énoncés
  universels vérifiés sur générations reproductibles (graines fixes) et
  un différentiel génératif Python ↔ moteur Lean intégré à la suite
  `unittest`, sans jamais présenter un échantillon comme une preuve.
- **Travaux réalisés :** `tests/test_properties.py` (nouveau) :
  idempotence de `normaliser` sur corpus piégeux 20 entrées (combining,
  ligatures, `İ`, `ß`, `ﬀ`, casse-scènes) ; invariants du chargeur sur
  fichier sale seedé (sortie ⊆ `a-z`, minuscules, longueur ≥ min pour
  min ∈ {1,2,3}) ; indépendance à l'ordre des lignes (5 ordres) ;
  reproductibilité inter-instances ; invariants des suites sur 60
  dictionnaires aléatoires seedés (admissibilité par `verifier_suite`,
  sans répétition, longueurs non croissantes, tête = départ, queue ⊆ D) ;
  gardes déterministes de performance par nombre d'états épinglé sur le
  vrai dictionnaire, instance fraîche (`amuserais` = 104 états, suite de
  18 ; `partiels` = 259 états) ; mots de longueur maximale 21
  (`cinematographiquement`, `constitutionnellement` : isolés, suites
  admissibles). `tests/test_differential_lean.py` (nouveau) : 24 cas
  seedés (alphabet `abcd`, mots 2–4, |D| ∈ [1,14], départ dedans/dehors,
  min ∈ {1,2}) — accord triple exécutable Lean = DP Python = oracle
  exhaustif (sauté si binaire absent). `tests/test_lean_cli.py` : +1 test
  épinglant la divergence assumée dictionnaire vide (moteur : suite
  triviale prouvée `best_empty_dict`, code 0 ; CLI Python : code 2 en
  amont, donc aucun écart en mode `--certifie`).
- **Couverture des cas requis par la mission :** entrées vides (CLI des
  deux moteurs, Phase 6) ; mots minimaux (longueur = min, oracle et
  exhaustif) et maximaux (21 lettres ci-dessus, scan des 85 574 départs) ;
  Unicode et accents (`test_normalisation.py`, corpus Phase 7) ; mots
  répétés (doublons fusionnés au chargement ; suites sans répétition) ;
  solutions multiples équivalentes (départages testés en
  `test_reference_comparison.py`) ; dictionnaires vides et incomplets
  (ci-dessus ; oracle sur sous-ensembles arbitraires) ; fichiers
  illisibles et entrées malformées (Phase 2/6) ; très grandes entrées :
  chaîne de 1 099 maillons testée, mais aucun test à 10⁵ caractères —
  temps quadratique de génération des candidats par construction ;
  clause ressources de la spécification (§10.9), pas de borne de temps
  annoncée. **Limite assumée :** génération seedée = échantillon
  reproductible, pas preuve sur CPython.
- **Fichiers modifiés :** `tests/test_properties.py` (nouveau),
  `tests/test_differential_lean.py` (nouveau), `tests/test_lean_cli.py`
  (+1 test), `docs/trust-boundary.md` (§4), `docs/certification.md`,
  `README.md` (compteurs 147 → 157), ce fichier. Aucun code de production
  ni Lean modifié.
- **Commandes et résultats réels :**
  `python -B -m unittest discover -s tests` → **157 tests OK** en 16,7 s
  (147 + 8 propriétés + 1 différentiel + 1 CLI Lean ; différentiel non
  sauté, binaire présent : accord triple sur les 24 cas seedés).
- **Anomalies détectées :** aucune divergence nouvelle ; la divergence
  « dictionnaire vide » moteur/CLI Python, connue, est désormais épinglée
  par un test des deux côtés.
- **Risques résiduels :** inchangés (correspondance Python↔`bestDP`
  testée, non prouvée sur CPython ; normalisation Unicode testée, non
  formalisée comme comportement CPython).
- **Décision :** Phase 7 terminée. Arrêt avant la Phase 8, conformément
  à l'instruction (validation utilisateur requise avant toute Phase 8).

## Mission 2 — Phase 8 : inventaire de la Trusted Computing Base

- **Objectif :** inventorier exhaustivement ce en quoi consiste la
  confiance — affirmation par affirmation — avec versions épinglées
  revérifiées, modes de défaillance (silencieux/bruyant) et
  atténuations, sans modifier de code de production.
- **Travaux réalisés :** nouveau `docs/tcb.md` : TCB par affirmation
  (modèle → binaire → `--certifie` → défaut Python → dictionnaire →
  CI) ; kernel Lean 4.36.0 (`611c117b…`) + Lake 5.0.0 + axiomes
  `[propext, Classical.choice, Quot.sound]` ; Mathlib `fc4f59e…`
  (`import Mathlib` effectif dans `Basic.lean`, 8 dépendances
  transitives épinglées au manifeste) et cache `lake exe cache get`
  (`.olean` téléchargés, non reconstruits — surface de distribution) ;
  compilateur/runtimé Lean + compilateur C pour `mots_verifie` ;
  couche I/O `Main.lean` non prouvée mais testée/fail-safe ;
  CPython local 3.10.11/Unicode 13.0.0 vs CI 3.12/15.0.0, stdlib seule
  (8 modules recensés) ; **identité du binaire moteur non authentifiée**
  (ordre `--moteur` > arbre local > `PATH`, aucun hash épinglé) ;
  SHA-256 de `D_2` jamais revérifié à l'exécution ; source Lexique 383
  via `urllib` sans hash d'origine ; chaîne CI flottante (actions `@v4/@v5`,
  `ubuntu-latest`, Python 3.12 patch flottant, elan installé depuis
  `master` sans hash) et **exécution GitHub toujours non observée** ;
  validation humaine de la spécification en attente ; hors-TCB explicite
  (tests/oracle pour les preuves, `sitegrab/`, `archive/`, licence absente).
- **Fichiers modifiés :** `docs/tcb.md` (nouveau), `docs/trust-boundary.md`
  (§8), `docs/certification.md` (§5, §7), `docs/architecture-correspondance.md`
  (renvoi), ce fichier (critère TCB + cette section). **Aucun code ni
  théorème modifié.**
- **Commandes et résultats réels :**
  - Versions locales revérifiées : Python 3.10.11, Unicode 13.0.0,
    Lean 4.36.0 `611c117b…`, Lake 5.0.0.
  - Grep `sorry|unsafe|native_decide|ofReduceBool|extern|implemented_by`
    sur `lean/` : occurrences uniquement en commentaires.
  - `lake env lean Mots/Axioms.lean` relancé : 33 théorèmes,
    `[propext, Classical.choice, Quot.sound]` uniquement, ni `sorryAx`
    ni `Lean.ofReduceBool`.
  - Imports Python de `mots.py` énumérés par AST : stdlib uniquement.
  - Suite complète relancée : **157 tests OK** (16,2 s), inchangée —
    aucun code touché dans cette phase.
- **Anomalies détectées :** aucune anomalie nouvelle de correction ;
  l'inventaire confirme et précise les surfaces déjà connues (CI
  flottante, elan `master`, cache Mathlib téléchargé, binaire moteur
  non authentifié, hash du dictionnaire non revérifié à l'exécution).
  Traitement (pinning, reconstruction depuis les sources) : Phase 9.
- **Risques résiduels :** inchangés sur le fond ; ils sont désormais
  énumérés avec leurs versions exactes dans `docs/tcb.md` §3.
- **Décision :** Phase 8 terminée. Arrêt avant la Phase 9 (reproductibilité
  de la compilation et exécution GitHub observée), conformément à
  l'instruction de ne procéder phase par phase que sur validation.

## Mission 2 — Phase 9 : reproductibilité CI et exécution GitHub observée

- **Objectif :** fermer les surfaces flottantes de la chaîne CI
  (§2.8 de `docs/tcb.md`) et passer du pipeline écrit à une exécution
  GitHub **observée**, en distinguant ce qui est prouvé localement de ce
  qui reste à observer.
- **Découverte structurante :** le dépôt étant public, l'API GitHub
  (lecture sans authentification) révèle qu'une exécution réelle a déjà
  eu lieu — run n°1 `49222656749` sur `789f9b6` (2026-12-14) :
  job `python` **success** ; job `lean` success sur installation elan,
  cache Mathlib, `lake build`, contrôle d'axiomes et exemples de
  référence, puis **échec en < 1 s** sur l'étape de comparaison
  Lean/Python (job Lean sans `setup-python` : `python` absent de
  l'image runner). Toutes les étapes porteuses de preuve ont donc
  réussi sur GitHub ; l'échec est un défaut d'environnement, corrigé
  ci-dessous. Cette observation remplace le statut antérieur
  « jamais observée » des Phases 1–8 (constat depuis l'environnement
  local sans API).
- **Travaux réalisés :**
  - Workflow épinglé : `actions/checkout@11bd7190…` (v4.2.2) et
    `actions/setup-python@0b93645e…` (v5.3.0) par SHA de commit
    (récupérés via l'API GitHub, aucun hash inventé) ; runners
    `ubuntu-24.04` ; Python `3.12.7` exact (Unicode 15.0.0) ;
    script elan téléchargé à la révision `a39a93da…` avec vérification
    SHA-256 (`4e745b03…`, calculé sur le fichier réellement téléchargé)
    avant exécution ; `setup-python` ajouté au job Lean (correction du
    run n°1).
  - **Décision cache Mathlib :** `lake exe cache get` conservé —
    reconstruire Mathlib `v4.36.0` depuis les sources dépasse les
    60 min du job (build avec cache : ~13,5 min sur le run n°1) ;
    risque documenté (`docs/tcb.md` §2.3), borné par le contrôle
    d'axiomes CI.
  - YAML validé localement (`yaml.safe_load`) ; l'étape qui avait
    échoué sur GitHub (`python tools/compare_lean.py`) passe
    localement : « Aucune divergence sur 18 mot(s) ».
- **Fichiers modifiés :** `.github/workflows/certification.yml`,
  `docs/tcb.md` (§2.3, §2.8, synthèse), `docs/certification.md` (§5, §7),
  ce fichier. Aucun code applicatif ni théorème modifié.
- **Commandes et résultats réels :**
  - API GitHub : run n°1 et jobs détaillés lus (jobs `python` success,
    `lean` failure à l'étape 8) ; SHA d'actions et révision elan
    récupérés par API ; script elan épinglé téléchargé et hashé
    localement (`4e745b03…26727`, 10 191 octets).
  - `git push origin main` tenté en session d'audit → **`Permission
    denied (publickey)`** (clé `leHub` configurée pour `github.com`,
    vraisemblablement à phrase de passe, sans agent SSH dans la
    session ; les deux clés locales testées sont refusées). Aucun
    secret demandé ni utilisé.
  - Suite Python locale relancée avant amendement : 157 tests OK
    (inchangée hors CI/docs).
- **Anomalie détectée et corrigée :** échec du run n°1 à l'étape de
  comparaison du job Lean (environnement, pas preuve) — corrigé par
  `setup-python` épinglé dans les deux jobs.
- **Risques résiduels / limites :** le run n°2 post-épinglage n'a pas
  encore eu lieu (push bloqué par l'authentification SSH dans cette
  session) ; l'exécution complète verte sur GitHub reste donc **à
  observer** après un push interactif (`git push origin main` depuis
  un terminal où `leHub` est déverrouillée), puis lecture du verdict
  via l'API publique (runs du dépôt). Le cache Mathlib téléchargé et
  les images runner patchées par GitHub demeurent des surfaces
  documentées (§2.8), hors contrôle du dépôt.
- **Décision :** Phase 9 terminée pour l'épinglage et le diagnostic ;
  observation du run post-épinglage en attente du push utilisateur.
  Arrêt avant la Phase 10 (audit contradictoire), conformément au
  déroulement phase par phase.

## Mission 2 — Phase 10 : audit contradictoire

- **Objectif :** tenter activement de falsifier les affirmations du
  dossier (chemin par défaut, sûreté de `--certifie`, parité des CLI,
  Unicode/fichiers/ressources) plutôt que de les relire.
  Rapport complet : `docs/audit-mission2-phase10.md`.
- **Travaux réalisés :** 12 faux moteurs contre `--certifie` (suite
  non optimale/inadmissible, ligne piégée, code retour menteur, garbage,
  doublon, mauvais départ, `OSError`) — tous rejetés en code 3, aucun
  faux certifié ; 15 arguments malformés — aucun traceback ; parité
  Python↔Lean des codes sur dictionnaire propre : 11/11 ; fichiers
  piégés (BOM, CRLF, absence de `\n` final, doublons, ligne de
  100 000 caractères, espaces) traités des deux côtés ; déterminisme
  sous `PYTHONHASHSEED` ∈ {0,1,42} ; `--arbre` tronqué signalé ; chaîne
  géante `a^2500` résolue (~4 s) ; balayage différentiel élargi
  200 cas seedés contre l'oracle : 0 écart.
- **Anomalies détectées :** aucune anomalie critique ; aucune
  correction de code requise. Une divergence de chargeurs nouvelle,
  dans le sens sûr, a été **épinglée par tests** : dictionnaire aux
  octets UTF-8 invalides → Python filtre ligne par ligne (code 0),
  moteur Lean rejette le fichier entier (code 2 ; code 3 en
  `--certifie`). Mappings Unicode exotiques (`K→k`, `İ→i`, `Å→a`)
  confirmés conformes à la définition de `ν` (§2.1), dépendants de la
  version Unicode épinglée.
- **Limites assumées de l'audit :** pas de timeout moteur (un moteur
  substitué qui pend bloque `--certifie` — disponibilité, pas
  correction) ; profondeur > 20 000 non sondée en session (échec
  bruyant par construction) ; les surfaces hors session (identité du
  binaire, run CI post-épinglage en attente de push) restent celles de
  `docs/tcb.md`.
- **Fichiers modifiés :** `docs/audit-mission2-phase10.md` (nouveau),
  `tests/test_cli.py` (+1 test), `tests/test_lean_cli.py` (+1 test),
  `docs/tcb.md` (§2.4), `docs/trust-boundary.md`, `docs/certification.md`,
  `README.md` (compteurs 157 → 159), ce fichier.
- **Commandes et résultats réels :** sondes exécutées en session
  (12/12 faux moteurs, 39/39 CLI/fichiers/Unicode/ressources, fuzz
  200 cas 0 écart) ; `python -B -m unittest discover -s tests` →
  **159 tests OK** (15,3 s).
- **Décision :** Phase 10 terminée — audit contradictoire clos sans
  anomalie critique. Arrêt avant la phase suivante (clôture), sur
  validation.

## Audit contradictoire des preuves mathématiques (mission dédiée)

- **Objectif :** vérifier intégralement la validité mathématique des
  preuves Lean existantes — inventaire des théorèmes, contrôle
  d'axiomes exact, audit de `optimal` et `bestDP_eq_best`/`SegInv`,
  résolution de la contradiction apparente D4, reconstruction en
  environnement propre — sans modifier les théorèmes établis.
  Rapport complet : `docs/audit-mathematique-preuves.md`.
- **Prémisse corrigée :** `Axioms.lean` contenait déjà **33**
  `#print axioms` (le « 23 » de la mission datait d'avant les Phases
  3/5) ; l'écart réel était la couverture : 86 déclarations
  `theorem`/`lemma`, dont des importants non contrôlés directement
  (`parseDict_subset_sigma/length_ge`, `chainOk_sound`, complétude de
  `successorsL`, lemmes `SegInv`, exemples, lemme-pont de `Main.lean`).
- **Travaux (Phase A, lecture seule puis falsification) :**
  - `optimal` : carburant exact (`vis.card + fuel = S.card`, cas
    fuel 0 impossible par cardinalité), complétude bidirectionnelle
    de `successorsL`, `best_valid` sans condition de carburant,
    `optimal_longest` sur le même carburant — conforme.
  - `bestDP_eq_best`/`SegInv` : extension interversion, inaccessibilité
    et réinitialisation après suppression, conservation des optima,
    même état initial `{start}` et même carburant que l'application
    (`Main.lean:135`, DP Python) — conforme.
  - Falsification exécutable : balayage Lean exhaustif (univers 14 mots,
    16 384 dictionnaires × 14 départs × `m`∈{1,2} = **458 752 cas**) :
    `best` = énumération brute-force indépendante (sans `successorsL`)
    = `bestDP` partout ; aucun contre-exemple.
  - D4 : règle voulue = **plus petit tuple** (spécification figée §10,
    `Order.lean`, `mots.py`, tests convergent) ; la note « maximise »
    visait l'ancienne v1 archivée. Contre-exemple minimal exhibé
    (`{ba, cab, cb, cba}`, départ `acb`, `m=2`).
  - Environnement propre : copie fraîche de `lean/` sans `.lake`,
    cache Mathlib, `lake build` 18 266 jobs, exécutable, axiomes
    (sortie identique au dépôt), exemples — réussis après relances sur
    échecs transitoires de lecture `.olean` (détaillés au rapport).
- **Travaux (Phase B, après présentation — aucune preuve modifiée) :**
  20 `#print axioms` ajoutés (53 directs dans `Axioms.lean`, sortie
  archivée dans `docs/audit-axiomes-sortie.txt`, rejeu identique) ;
  `#print axioms` du lemme-pont dans `Main.lean` (54e contrôle direct) ;
  harmonisation documentaire D4 dans `docs/specification.md` ;
  test explicite du contre-exemple D4 ; comptes d'axiomes et de tests
  corrigés (`CERTIFICATION.md`, `docs/certification.md`, `docs/lean.md`,
  `docs/tcb.md`, `docs/trust-boundary.md`, `README.md`).
- **Résultats réels :** `lake build` 18 266 jobs OK ;
  `lake build mots_verifie` OK avec ligne d'axiomes du lemme-pont
  (standard) ; 53 lignes d'axiomes archivées, aucun `sorryAx` /
  `ofReduceBool` (3 théorèmes en sous-ensemble `[propext, Quot.sound]`) ;
  suite Python **160 tests OK**.
- **Anomalies :** aucune faille de preuve ; écarts limités à la
  couverture du contrôle d'axiomes et à la documentation D4, corrigés
  ci-dessus. La reconstruction Mathlib depuis les sources n'a pas été
  exécutée (cache conservé, décision Phase 9).
- **Décision :** audit des preuves clos — les théorèmes critiques sont
  lus, falsifiés sans succès sur le petit domaine exhaustif, et tous
  les contrôles d'axiomes directs sont désormais énumérés et archivés.
- **Addendum CI (run n°2 observé) :** les Phases 2–10 ont été poussées
  par l'utilisateur ; le run n°2 (`49266991430`, `4bf41c7`) confirme
  l'épinglage (actions par SHA, elan rev+hash, `ubuntu-24.04`,
  Python 3.12.7) et le job `python` complet en succès ; le job `lean`
  réussit jusqu'aux exemples puis échoue instantanément à la
  comparaison — cause réelle (corrigeant le diagnostic de Phase 9) :
  `tools/compare_lean.py` cherchait `mots_verifie.exe` codé en dur,
  inexistant sous Linux. Correctif plateforme appliqué et vérifié
  localement ; run n°3 à observer après le prochain push.

## Validation finale indépendante des preuves Lean (2026-12-14)

- **Rapport :** `docs/validation-finale-preuves.md` ; sorties archivées
  dans `docs/validation-finale-sorties/` (index `README.md`).
- **Arbre validé :** clone Git frais hors OneDrive au SHA exact
  `441d55a02ebc49f838d7aec4938ae30fdc536890` (enfant de `46a394f`,
  arbre `lean/` inchangé vérifié via l'API GitHub publique).
- **Compilation reproduite :** `lake build` 18 266 jobs OK,
  `lake build mots_verifie` OK, exemples `Reference` OK, fumée de
  l'exécutable frais OK — après relances sur échecs transitoires de
  lecture `.olean` et un disque plein (anomalies consignées au
  rapport §6, aucune anomalie mathématique).
- **Axiomes contrôlés :** 53 lignes du clone identiques à
  `docs/audit-axiomes-sortie.txt` ; les 7 théorèmes critiques portent
  exactement `[propext, Classical.choice, Quot.sound]` ; dépendances
  déclaratives transitives relevées mécaniquement (27–35 constantes
  internes `Mots.*` par critique).
- **Porte automatisée :** nouveau `tools/check_axioms.py` (+ 8 tests
  synthétiques `tests/test_check_axioms.py`) branché dans le job Lean
  de la CI à la place du bloc `grep` ; vert sur le clone (rejeu sur
  sortie capturée) et sur le dépôt local (Lean en direct).
- **Suite Python :** 168 tests OK (160 + 8 porte).
- **Verdict maintenu (trois niveaux distincts, rapport §5) :**
  compilation reproduite ≠ axiomes contrôlés ≠ implémentation Python
  certifiée ; cette validation ne change rien au statut Niveau A de
  `mots.py`. Reconstruction Mathlib depuis les sources toujours non
  exécutée (résidu TCB assumé) ; run CI n°3 à observer après push.

## Plan de certification de bout en bout et exemple de référence (2026-12-14)

- **Plan :** `docs/plan-certification-bout-en-bout.md` (Phases 0–7 :
  gel/validation humaine, build authentifié, I/O Lean prouvée,
  enveloppe durcie, entrées épinglées, moteur rapide prouvé, gate de
  release, claim final) avec état d'avancement consigné par phase.
  Premier jalon tenté : push de `084653b` — toujours bloqué côté
  session (`Permission denied (publickey)`) ; run CI n°3 à observer
  après push utilisateur.
- **Exemple de référence :** `docs/exemple-plus-longue-suite.md` —
  plus longue suite optimale de `D_2` (18 mots depuis `amuserais`),
  vérifiée par triple accord DP Python / moteur Lean certifié sur
  clôture (66 mots, exit 0) / oracle exhaustif ; clôture archivée
  dans `docs/exemple-plus-longue-suite/cloture_amuserais.txt`.
  Les mots les plus longs de `D_2` (21 lettres) sont isolés
  (suite triviale).

## Phases du plan de bout en bout enclenchées (2026-12-14)

- **Phase 1 (partiel)** : `tools/release_manifest.py` +
  `docs/release-manifest.json` (hashes binaire/dictionnaire, toolchain,
  Mathlib, `git_head`). Double relink tenté : **trois hashes
  différents** — le binaire n'est pas bit-reproductible dans cet
  environnement ; l'épinglage vaut pour l'artefact distribué.
  Reconstruction Mathlib depuis les sources et signature : restantes.
- **Phase 2 (partiel)** : complétude du vérificateur prouvée —
  `verifier_complete`, `chainOk_complete` (`Mots/Verify.lean`) et
  `verifier_best_canonical` (`Main.lean`) : le code 3 du moteur est
  prouvé mort au carburant canonique (hors incidents IO). Porte
  d'axiomes verte sur 55 théorèmes (57 contrôles directs au total).
  Restent : extraction `runPure`, `parseArgs_spec`, décodage UTF-8.
- **Phases 3–4 (partiel)** : `--moteur-sha256` (binaire refusé avant
  exécution si l'épinglage fourni ne correspond pas) et
  `--dico-sha256` (hash sur les octets lus une fois, parsés depuis le
  même tampon), parseur de sortie moteur strictement ordonné ; spec
  §10.12. Épinglage optionnel (défauts inchangés) ; timeout moteur et
  provenance épinglée de `D_2` : restants.
- **Phase 5 (amorce)** : test de budget moteur sur clôture
  (`tests/test_moteur_budget.py`). Chargement/index/clôture prouvés :
  restants.
- **Phase 6 (partiel)** : `tools/release_check.py` (porte → tests →
  manifeste → fumée) ; **186 tests OK**. Fuzz permanent et relecture
  par un tiers : restants.
- **Phase 0/7** : matrice `docs/traceability.md` livrée ; validation
  humaine de la spécification, push (`084653b` et suivants, SSH de
  session toujours sans clé) et run CI n°3 restent des actions
  utilisateur. Aucune affirmation de certification de bout en bout
  n'est encore émise.
