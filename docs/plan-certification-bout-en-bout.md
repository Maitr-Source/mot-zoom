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
  consignés.
- [x] Porte automatisée d'axiomes branchée en CI
  (`tools/check_axioms.py`, commit `084653b`) ; **reste à pousser**
  (SSH de la session d'exécution sans clé : `Permission denied
  (publickey)`) puis observer le run CI n°3.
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
- [ ] Double build propre indépendant, comparaison des hashes du
  binaire et des `.olean`.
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
- [ ] Dans le domaine : résultat affiché = `best` au carburant
  canonique et `verifier` toujours vrai (le code 3 devient prouvé
  mort, via `best_valid`/`verifier_sound`).
- [ ] Coquille IO : toute exception (lecture, écriture, stdout
  fermé) convertie en code 2/3, plus de traceback hors contrat.
- [ ] Nouveaux théorèmes critiques dans le contrôle d'axiomes.

## Phase 3 — Enveloppe `--certifie` durcie

- [x] Fail-safe actuel : revérification + égalité DP exigées, tout
  désaccord → code 3 ; batterie adversariale Phase 10 (12/12 faux
  moteurs rejetés).
- [ ] **Authentification du binaire moteur** : refus si SHA-256 ≠
  manifeste de release ; pas de recherche `PATH` en mode certifié.
- [ ] Protocole strict : pas de shell, timeout, plafond de sortie.
- [ ] Parser total de la sortie du moteur (grammaire + fuzz) ;
  tout écart → code 3.
- [ ] Extension adversariale : sorties forgées/tronquées/permutées.

## Phase 4 — Entrées : normalisation et dictionnaire

- [x] Hash de `D_2` figé (`910e5e38…`) + test d'intégrité ; contrat
  `parseDict` prouvé côté Lean ; prédicat Σ prouvé dans les deux sens.
- [ ] Sortir `ν`/`unicodedata` du chemin certifié : entrées ASCII
  `a-z` déjà normalisées exigées en mode certifié (refus sinon).
- [ ] Revérification runtime du SHA-256 sur les octets effectivement
  parsés (lecture unique en mémoire, pas de TOCTOU), pour l'affirmation
  « sur `D_2` ».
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
  régression sur `D_2` complet.

## Phase 6 — Assurance continue et gate de release

- [x] Porte d'axiomes automatisée (`tools/check_axioms.py`, 8 tests
  synthétiques) ; suite Python 168 tests ; scan des 85 574 départs.
- [ ] Script de release unique (`tools/release_check.py`) : clone →
  build → porte → tests → fumée → hashes vs manifeste.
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

## 9. État au 2026-12-14

| Phase | État |
|---|---|
| 0 Gel/spec | Validations humaines et push en attente (action utilisateur) ; porte CI livrée en local (`084653b`) |
| 1 Production | Reproductibilité démontrée une fois (clone frais) ; double-build, signature, Mathlib-sources : restants |
| 2 I/O Lean | Contrats `parseDict`/`parseArgs` testés ; preuves `runPure` : restantes |
| 3 Enveloppe | Fail-safe + adversariale Phase 10 en place ; authentification du binaire : restante |
| 4 Entrées | Hash figé/testé ; revérification runtime et provenance épinglée : restantes |
| 5 Moteur rapide | Mesures connues (`best` 4,8 s sur clôture 66 mots) ; optimisations prouvées : restantes |
| 6 Assurance | Porte d'axiomes, 168 tests, exemple de référence vérifié ; `release_check.py` : restant |
| 7 Claim | Documentation continue ; claim final : après les phases ci-dessus |
