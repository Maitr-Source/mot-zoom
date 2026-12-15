# Plan d'action — certification de bout en bout

> Plan établi le 2026-12-14 et suivi dans ce dépôt. État d'avancement
> consigné par phase (§9). Complète `docs/tcb.md` (inventaire des
> résidus) et `docs/architecture-correspondance.md` (option B retenue).

## 0. Affirmation cible et principe

« De bout en bout » ne supprime pas toute TCB : le noyau Lean, le
compilateur, l'OS et le matériel restent supposés. L'objectif est
l'affirmation unique et vérifiable :

> Pour toute invocation de l'exécutable certifié dans le domaine de la
> spécification §10 figée, avec un dictionnaire dont le SHA-256 est
> celui épinglé, le programme affiche exactement la suite optimale D4,
> ou sort en code 2/3 — jamais une suite fausse présentée comme
> certifiée.

Propriété directrice : **fail-safe** (aucun faux « certifié ») prime
sur la complétude.

## Phase 0 — Gel du périmètre et validation de la spécification

Prérequis bloquant de tout le reste.

- [ ] Validation humaine de `docs/specification.md` §10 par un
  relecteur distinct de l'auteur ; signature datée et hash du document
  consignés. **En attente (action utilisateur — non réalisable par une
  session automatisée).**
- [x] Porte automatisée d'axiomes branchée en CI
  (`tools/check_axioms.py`, commit `084653b`) ; **poussée en attente**
  (SSH de la session sans clé : `Permission denied (publickey)`,
  une tentative) puis observer le run CI.
- [ ] Matrice des configurations certifiées : points d'entrée
  (`mots_verifie` direct ; `mots.py --certifie` durci), plateformes,
  versions épinglées, `--strict` inclus, `--arbre` hors certification.
- [ ] Posture de menace tranchée (bugs accidentels seuls, ou aussi
  substitution malveillante binaire/dictionnaire/`PATH`) et variante
  « dictionnaire quelconque » vs « `D_2` épinglé ».
- [ ] Matrice de traçabilité exigence §10 → théorème/test/ligne TCB.

## Phase 1 — Chaîne de production reproductible et authentifiée

- [x] Compilation reproduite sur clone frais (validation finale,
  `docs/validation-finale-preuves.md`) ; versions épinglées (actions
  par SHA, elan révision+SHA-256, runner, Python 3.12.7).
- [ ] Vérification SHA-256 de la distribution Lean téléchargée
  (aujourd'hui seul elan est hash-vérifié en CI).
- [x] Manifeste de release (`tools/release_manifest.py`,
  `docs/release-manifest.json` : hashes du binaire, du dictionnaire,
  toolchain, révision Mathlib, `git_head`).
- [ ] Double build propre indépendant, comparaison des hashes du
  binaire et des `.olean`. **Tenté : trois relinks successifs ont
  donné trois hashes différents (`50e0…`, `f3c3…`, `3c61…`) — le
  binaire n'est pas bit-reproductible dans cet environnement ; reste
  à investiguer (flags déterministes/cause), l'épinglage ne vaut que
  pour l'artefact distribué.**
- [ ] Reconstruction Mathlib depuis les sources pour la release
  (repli documenté : cache + porte d'axiomes, `docs/tcb.md` §2.3).
- [ ] Signature des artefacts de release et manifeste unique
  (hashes code, binaire, dictionnaire, versions).

## Phase 2 — Preuve de la couche I/O de `Main.lean`

Plus gros chantier formel. Réduire `Main.lean` à un noyau pur prouvé
(`runPure : args → contenu → issue`) et une coquille IO mince :

- [ ] `parseArgs_spec` : caractérisation complète du parsing et
  précédence des validations (Phase 6 figée en lemmes).
- [ ] Spécification du décodage UTF-8 du contenu lu et de son
  égalité à `parseDict` (contrats `parseDict_subset_sigma` déjà
  prouvés) ; alignement du contrat sur les octets invalides (Phase 10).
- [ ] `showWord`/format numéroté : inversion sans ambiguïté.
- [x] Dans le domaine : résultat affiché = `best` au carburant
  canonique et `verifier` toujours vrai (le code 3 devient prouvé
  mort, via `best_valid`/`verifier_sound`) : `verifier_complete` +
  `chainOk_complete` (`Mots/Verify.lean`) et `verifier_best_canonical`
  (`Main.lean`) livrés et contrôlés. Reste l'extraction `runPure`
  reliant ce théorème pur au texte exact de `main`.
- [ ] Coquille IO : toute exception (lecture, écriture, stdout
  fermé) convertie en code 2/3, plus de traceback hors contrat.
- [ ] Nouveaux théorèmes critiques dans le contrôle d'axiomes.

## Phase 3 — Enveloppe `--certifie` durcie

- [x] Fail-safe actuel : revérification + égalité DP exigées, tout
  désaccord → code 3 ; batterie adversariale Phase 10 (12/12 faux
  moteurs rejetés).
- [x] **Authentification du binaire moteur** : `--moteur-sha256 HEX`
  vérifie le SHA-256 avant exécution (divergence → code 2), valeurs du
  manifeste de release. Optionnelle (défaut historique inchangé) —
  l'imposer par défaut reste une décision de configuration (Phase 0).
- [ ] Protocole strict : timeout et plafond de taille de sortie du
  moteur (pas de shell déjà garanti par `subprocess.run` en liste).
- [x] Parser total de la sortie du moteur : numérotation contiguë
  dès 1 et mots `a-z` exigés, sinon rejet (code 3 via liste vide) ;
  fuzz de grammaire : restant.
- [ ] Extension adversariale : sorties forgées/tronquées/permutées.

## Phase 4 — Entrées : normalisation et dictionnaire

- [x] Hash de `D_2` figé (`910e5e38…`) + test d'intégrité ; contrat
  `parseDict` prouvé côté Lean ; prédicat Σ prouvé dans les deux sens.
- [ ] Sortir `ν`/`unicodedata` du chemin certifié : entrées ASCII
  `a-z` déjà normalisées exigées en mode certifié (refus sinon).
- [x] Revérification runtime du SHA-256 sur les octets effectivement
  parsés (lecture unique en mémoire, pas de TOCTOU), pour l'affirmation
  « sur `D_2` » : `--dico-sha256 HEX` livré (spec §10.12). Optionnel —
  l'imposer en mode certifié reste une décision de configuration ;
  extraction complète de `ν` du chemin certifié : restante.
- [ ] Provenance `D_2` épinglée : hash du TSV Lexique source,
  reconstruction propre de `mots_fr.txt`, comparaison de hash.

## Phase 5 — Moteur Lean performant prouvé

Sans optimisation, le chemin certifié reste théorique (chargement
`Finset` complet ~706 s ; `best` sans mémoïsation).

- [ ] Chargement efficace (structure équilibrée) prouvé égal à
  `parseDict`.
- [ ] Indexation par classes d'anagrammes prouvée équivalente à
  `successorsL`.
- [ ] Théorème de clôture : optimiser sur la clôture atteignable =
  optimiser sur `D` (remplace l'usage empirique de
  `tools/closure.py` dans la chaîne certifiée).
- [ ] DP mémoïsée Lean prouvée égale à `best` (via `bestDP_eq_best`)
  si les mesures le justifient ; budgets de temps en tests de
  régression sur `D_2` complet. Premier budget livré :
  `tests/test_moteur_budget.py` (clôture 66 mots, < 60 s) ; les
  optimisations prouvées restent à faire.

## Phase 6 — Assurance continue et gate de release

- [x] Porte d'axiomes automatisée (`tools/check_axioms.py`, 8 tests
  synthétiques) ; suite Python 168 tests ; scan des 85 574 départs.
- [x] Script de release unique (`tools/release_check.py`) : porte →
  tests → manifeste → fumée sur arbre présent. Reste l'étape
  « clone frais + build » (celle de la validation finale).
- [x] Exemple de référence vérifié de bout en bout :
  `docs/exemple-plus-longue-suite.md` (plus longue suite optimale du
  vrai dictionnaire, triple accord DP/moteur/oracle).
- [ ] Fuzz CLI permanent (args, UTF-8, fichiers hostiles, stdout
  fermé) à graines reproductibles.
- [ ] Relecture indépendante de la release par un tiers.

## Phase 7 — Documentation du claim final

- [ ] Réécriture synchronisée de `CERTIFICATION.md`,
  `docs/trust-boundary.md`, `docs/tcb.md` autour de l'affirmation du
  §0, TCB résiduelle bornée et assumée.
- [ ] Étiquetage à l'exécution du chemin non certifié s'il subsiste.
- [ ] `LICENSE` (distribution), tags/releases signés.

## 8. Séquencement

0 (gel, bloquant) → 1 et 4 en parallèle → 2 (I/O prouvée) → 5
(moteur rapide) → 3 (enveloppe) → 6 (gate) → 7 (claim).

Variante réduite si l'effort doit être borné : binaire direct seul,
Linux seul, entrées ASCII seules, dictionnaire quelconque — Phases
0, 2, 4.1 et 6 suffisent.

## 9. État au 2026-12-15

| Phase | État |
|---|---|
| 0 Gel/spec | Matrice de traçabilité livrée (`docs/traceability.md`) ; **validation humaine en attente** (action utilisateur — non réalisable par une session automatisée) ; porte CI livérée en local et verte (`084653b`) ; push/run CI bloqué par l'absence de clé SSH de la session (une tentative poussée, `Permission denied`) |
| 1 Production | Manifeste livré (`docs/release-manifest.json`) ; double relink : hashes différents initialement (cause = horodatage COFF du lien lld ; **résolue** par `SOURCE_DATE_EPOCH=0` en CI, docs `docs/reproductibilite.md`, double clean-build identique vérifié localement : exe + 8 oleans identiques) ; reproductibilité bit-à-bit limitée au même environnement/chemin (constaté) ; Mathlib-sources et signature : restants |
| 2 I/O Lean | Complétude du vérificateur prouvée (`verifier_complete`, `verifier_best_canonical`, porte 55+17 verte) ; noyau pur `precheck`/`loadPure`/`loadFast` prouvé (`loadFast_eq_loadPure`, `loadPure_subset_sigma`) ; équations `parseArgs` partielles (5 branches sur ~12) ; extraction `runPure` complète/UTF-8 : restantes |
| 3 Enveloppe | `--moteur-sha256` + parseur strict livrés (tests `test_sha_options`) ; **timeout/plafond sortie livrés** (`--moteur-timeout` 600 s, `--moteur-sortie-max` 10 Mo, `Popen` + `kill`, code 3, tests `test_moteur_bornes`) |
| 4 Entrées | **`--dico-sha256` livré** ; **provenance `D_2` épinglée** : TSV Lexique SHA-256 `637ba37a…e52b` téléchargé, reconstruction bit-identique (`910e5e38…`, diff 0), contrôle par défaut dans `build_dictionnaire.py` (`--sha256`/`aucune`), tests `test_build_dictionnaire` ; sortie complète de `ν` du chemin certifié : restante |
| 5 Moteur rapide | **Chargeur rapide prouvé égal à `loadPure`** (`loadFast`, tri `mergeSort`, déduplication consécutive, `loadFast_eq_loadPure` ; ~0,4 s sur D_2 complet vs ~12 min annoncé) ; théorème de clôture `best_closureWords_eq` livré ; DP mémoïsée et index anagrammes : restants ; budget test `test_moteur_budget` (clôture < 60 s) + budget chargement |
| 6 Assurance | Porte d'axiomes, **200 tests**, exemple vérifié, gate `tools/release_check.py` (+ étape clone frais) livrés ; fuzz permanent et relecture tiers : restants |
| 7 Claim | Documentation continue (spec §10.12, traçabilité, TCB à jour) ; claim final : **après** validation humaine de la spec et push/run CI vert |
