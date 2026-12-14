# Audit mathématique contradictoire des preuves Lean — mot-zoom

> Mission d'audit des preuves (2026-12-14) : vérifier, sans modifier les
> théorèmes établis, que les affirmations de certification correspondent
> exactement à ce qui est prouvé et contrôlé. Méthode : lecture des
> énoncés et des preuves critiques, tentative de falsification exécutable
> (balayage exhaustif du petit domaine en Lean), contrôle d'axiomes
> relancé, reconstruction en environnement propre. **Aucune faille de
> preuve n'a été trouvée** ; les écarts relevés concernent la couverture
> du contrôle d'axiomes et la documentation (corrigés en Phase B, voir
> §7, après présentation de cet audit).

## 0. Prémisse de la mission, corrigée par l'inventaire

La mission partait de « `Axioms.lean` contient 23 commandes, la
documentation en annonce 33 ». L'inventaire réel (2026-12-14) :
**33 commandes `#print axioms`** dans `lean/Mots/Axioms.lean`
(lignes 16–48), sortie relancée : 33 lignes, axiomes standard
uniquement. Le « 23 » est le compte d'avant les Phases 3 (+7 théorèmes
de cas limites) et 5 (+3 contrat d'entrée) de la Mission 2 — la
documentation (33) avait raison sur le nombre.

L'écart réel est ailleurs : **86 déclarations** `theorem`/`lemma`
existent (85 dans `lean/Mots/*.lean`, 1 dans `lean/Main.lean`), dont
seuls 33 étaient contrôlés directement. Le présent audit établit la
liste des importants non contrôlés (§1) ; la Phase B les ajoute.

## 1. Inventaire des théorèmes et couverture du contrôle d'axiomes

### 1.1 Contrôlés directement avant audit (33)

`stepB_iff`, `reach_iff_pathFrom`, `Reach.nodup`, `Reach.length_ge`,
`better_trichotomy`, `ge_cons`, `foldl_ge_mem`, `best_valid`,
`best_dominates`, `optimal`, `optimal_longest`, `verifier_sound`,
`ge_antisymm`, `bestDP_valid`, `bestDP_dominates`, `bestDP_optimal`,
`bestDP_eq_best`, `pathFrom_iff_specPath`, `optimal_spec`,
`optimal_strict`, `eq_best_of_dominates`, `Reach.sigmaWord`,
`sigma_lex_iff`, `step_length_le`, `best_eq_self_of_no_successors`,
`best_short_start`, `best_short_start_canonical`,
`bestDP_short_start_canonical`, `pathFrom_short_start_eq`,
`best_empty_dict`, `isSigmaWordB_eq_true`, `mem_parseDict`,
`optimal_spec_sigma`.

### 1.2 Importants non contrôlés directement avant audit (21)

Critère « important » : théorème porteur pour la certification, ou
appartenant aux familles parsing/alphabet/spécification, complétude de
la génération, ou invariant `SegInv` — examinés aux §2–§4.

| Théorème | Source | Famille |
|---|---|---|
| `parseDict_subset_sigma` | `Spec.lean:281` | parsing/alphabet |
| `parseDict_length_ge` | `Spec.lean:287` | parsing |
| `chainOk_sound` | `Verify.lean:37` | contrôle exécutable |
| `sigmaWord_tail` | `Spec.lean:115` | alphabet |
| `mem_successors` | `Basic.lean:102` | complétude |
| `mem_deletions_of_supOp`, `mem_swaps_of_intOp` | `Search.lean:54/58` | complétude |
| `step_of_mem_successorsL`, `mem_successorsL_of_step` | `Search.lean:63/68` | complétude |
| `mem_swapSuccs`, `mem_delSuccs`, `step_length_cases` | `DP.lean:41/50/62` | DP |
| `segInv_self`, `segInv_insert_swap`, `segInv_del`, `segInv_notMem_full_of_swap`, `segInv_notMem_full_of_del` | `DP.lean:108–161` | invariant SegInv |
| `exemple1_eq`, `exemple2_eq`, `exemple3_eq` | `Reference.lean:46–49` | exemples (par `decide`) |

Plus, hors bibliothèque `Mots` : **`Main.isSigmaWord_eq_isSigmaWordB`**
(`Main.lean:54`), lemme-pont entre le prédicat `a-z` exécutable du
binaire et le prédicat formalisé — jamais imprimé nulle part.

Nuance de couverture transitive : `#print axioms` d'un théorème terminal
(`optimal_spec_sigma`, `bestDP_eq_best`, `optimal`, …) inclut déjà les
axiomes de toutes ses dépendances *effectivement utilisées*, donc une
partie des lemmes ci-dessus (`parseDict_*` via `mem_parseDict`,
`chainOk_sound` via `verifier_sound`, les `segInv_*` via `bestDP_*`)
était déjà couverte quant aux axiomes. Le contrôle direct reste
nécessaire pour l'affirmation exacte « ce théorème ne dépend que de … »
et c'est lui que la Phase B ajoute (nouveau total : 54 contrôles directs ;
voir §7).

### 1.3 Auxiliaires non contrôlés directement (38, assumés)

Helpers d'ordre (`better_irrefl/asymm/trans`, `Ge.length_le`,
`ge_of_not_better`, `ge_trans`, `pick_eq_left/right`,
`pick_is_left_or_right`, `ge_pick_left/right`, `better_cons_cons`,
`foldl_pick_ne_nil`, `lastLen_cons`), de base (`delAt_length`,
`swp_length`, `isDel_iff`, `isSwp_iff`, `Reach.head/mem/tail_notMem`,
`Reach.toPath`, `PathFrom.toReach`), de recherche (`best_zero/succ`,
`foldl_preserve`, `foldl_ge_init`), de DP (`bestDP_zero/succ`), de
spécification (`char_lt_iff_val`). Ils ne sont cités par aucun document
de certification comme résultats ; leurs axiomes sont ceux des
théorèmes terminaux qui les utilisent (couverture transitive). Les
énoncés terminaux cités dans la documentation sont, eux, tous dans la
liste §1.1 ou §1.2 — vérifié par relecture croisée
(`docs/certification.md` §3, `docs/trust-boundary.md` §2).

## 2. Audit de `Mots.optimal`

Énoncé exact (`Search.lean:186`) :

```lean
theorem optimal (D : Finset Word) (m : Nat) (start : Word) :
    PathFrom D m {start} start (best D m ((insert start D).card - 1) start {start}) ∧
    ∀ q, PathFrom D m {start} start q →
      Ge (best D m ((insert start D).card - 1) start {start}) q
```

| Point audité | Vérification | Verdict |
|---|---|---|
| Borne de carburant | `best_dominates` exige l'invariant `vis.card + fuel = S.card` avec `S = insert start D` ; à l'appel de `optimal`, `1 + (S.card − 1) = S.card` (card ≥ 1 prouvé) ; l'induction conserve l'invariant (`insert v vis` croît d'1 quand `v ∉ vis`, fuel décroît d'1). Cas fuel 0 : tout `Reach.more` est impossible par cardinalité (`omega` après `card_le_card`) — la borne est donc *exacte*, pas seulement suffisante. | conforme |
| Exhaustivité de `successorsL` | `mem_successorsL_of_step` (tout `Step` est engendré : `stepB_iff` + `mem_deletions_of_supOp`/`mem_swaps_of_intOp`) et `step_of_mem_successorsL` (réciproque via `stepB_iff`). Ni excuse ni doublon manquant : les échanges identiques/lettres égales sont inclus dans `swaps`, sans effet sémantique (filtrés par `vis`). | conforme |
| Absence de répétitions | `Reach.nodup` (contrôlé) : la construction `more` exige `v ∉ vis` ; `PathFrom` via `Reach.toPath`. | conforme |
| `best_valid` (`Search.lean:131`) | Hypothèses minimales `D ⊆ S`, `vis ⊆ S`, `w ∈ S`, `w ∈ vis` — **aucune condition de carburant** : la validité vaut pour tout fuel, ce qui est plus fort que revendiqué. Le repli préserve `Reach` (`foldl_preserve` + `pick_is_left_or_right`). | conforme |
| Domination universelle | `best_dominates` : induction carburant, `foldl_ge_mem` (le candidat `v` du chemin arbitraire est dans le repli via `mem_successorsL_of_step`), `ge_cons` (préfixe commun `w`). | conforme |
| `optimal_longest` (`Search.lean:210`) | Même carburant que `optimal` (texte identique) ; conséquence directe de la domination via `Ge.length_le`. Aucune divergence de borne entre les deux énoncés. | conforme |

**Falsification exécutée.** Balayage exhaustif en Lean (fichier
temporaire, supprimé après coup) : univers = 14 mots sur `{a,b}` de
longueurs 1–3, tous les `D` (2¹⁴ = 16 384), tous les départs (14),
`m` ∈ {1,2} → **458 752 cas**. L'oracle de référence énumère les chemins
en filtrant l'univers complet par `stepB` (sans `successorsL`) et prend
le maximum par `pick`. Résultat : `best = optimum brute-force` dans
tous les cas. Aucun contre-exemple, aucune hypothèse insuffisante
décelée ; les hypothèses des lemmes sont exactement celles des usages.

## 3. Audit de `bestDP_eq_best` et de l'invariant `SegInv`

Énoncé exact (`DP.lean:279`) :

```lean
theorem bestDP_eq_best (D : Finset Word) (m : Nat) (start : Word) :
    bestDP D m ((insert start D).card - 1) start {start} =
      best D m ((insert start D).card - 1) start {start}
```

prouvé par `ge_antisymm` des deux optimalités (`bestDP_optimal`,
`optimal`) — la domination mutuelle sur les mêmes états initiaux et le
même carburant.

`SegInv seg full w` (`DP.lean:103`) : `seg ⊆ full`, `w ∈ seg`, tous les
mots de `seg` ont la longueur de `w`, et tout mot de `full` hors `seg`
est strictement plus long que `w`.

| Point audité | Vérification | Verdict |
|---|---|---|
| Extension après interversion | `segInv_insert_swap` : `v` de même longueur que `w` ; `seg` reste homogène en longueur ; la dichotomie de `full` survit (`v` rejoint `seg`, les autres gardent leur branche, `omega` sur les inégalités strictes). | conforme |
| Inaccessibilité après suppression | `segInv_del` : `seg := {v}` ; les anciens mots de `seg` ont longueur `w.length = v.length + 1 > v.length` → branche « plus long » ; `segInv_notMem_full_of_del` : `v ∉ full` (ni dans `seg` — longueurs — ni plus long). Conséquence fidèle à la sémantique : après une suppression, les mots plus longs déjà visités ne peuvent plus être atteints (les longueurs ne croissent jamais). | conforme |
| Réinitialisation des visités | Côté interversion : `seg := insert v seg` (accumulation) ; côté suppression : `seg := {v}` — exactement le miroir de la DP Python (Phase 4 du dossier). `bestDP_dominates` distingue les deux cas via `step_length_cases` et applique le bon lemme dans chaque branche. | conforme |
| Conservation des optima | `bestDP_dominates` : même structure que `best_dominates`, avec `segInv_notMem_full_of_*` pour établir `v ∉ full` (le `Reach.more` de `bestDP_valid` exige `v ∉ full`, et la domination exige le même fait pour le cardinal). Aucun chemin admissible n'est écarté par l'état réduit : tout pas `Step` depuis `w` est soit une interversion vers un mot non visité de `seg` (donc de `full`), soit une suppression (toujours autorisée) — les deux replis de `bestDP_succ` couvrent ces cas via `mem_swapSuccs`/`mem_delSuccs`. | conforme |
| Carburant | `bestDP_dominates` : invariant `full.card + fuel = S.card`, maintenu des deux côtés (`insert v full` croît d'1 car `v ∉ full`) ; `bestDP_optimal` instancie `S = insert start D`, `seg = full = {start}`, fuel `(insert start D).card − 1` — identique à `optimal`. | conforme |
| État initial de l'application | Python : `Jeu.meilleure_suite` démarre avec visités `{start}`. Binaire Lean : `Main.lean:135` calcule `best D m (S.card − 1) start {start}` avec `S := insert start D`. L'égalité porte donc bien sur l'état et le carburant effectivement utilisés. | conforme |

**Falsification exécutée.** Dans le même balayage de 458 752 cas (§2) :
`bestDP = optimum brute-force` partout. L'égalité `bestDP_eq_best`
n'est pas seulement prouvée, elle est corroborée par exécution
exhaustive sur le petit domaine.

## 4. Audit D4 — détermination de la règle et contre-exemple

Recensement : règle 1 (longueur maximale) et règle 2 (mot final le plus
court) ne sont contestées nulle part. Sur la règle 3 :

- `docs/specification.md` §6.2 (l. 236) : « minimiser le tuple » — plus
  petit tuple ; la **note** l. 257 dit que « l'implémentation auditée
  maximise au contraire le tuple (voir `docs/audit.md`) » : cette
  remarque vise l'implémentation **v1 archivée** auditée dans
  `docs/audit.md`, pas `mots.py` actuel.
- La spécification **figée** (§10, l. 354–355, datée) tranche : « le
  plus petit tuple l'emporte », « interprétation déjà implémentée ».
- `lean/Mots/Order.lean` (`Better`/`pick`), `mots.py` (repli de la DP)
  et `tests/test_reference_comparison.py:94` implémentent tous le plus
  petit tuple. Les points « à valider » l. 292 et l. 304 sont des
  reliquats antérieurs à la décision §10.

**Règle métier voulue : le plus petit tuple lexicographique.**
La contradiction est documentaire (note périmée + points ouverts déjà
tranchés) ; modèle, implémentation et tests sont déjà alignés.
Harmonisation en Phase B (documentation seule ; aucun changement de
sémantique).

**Contre-exemple minimal** (trouvé par recherche exhaustive, `m = 2`) :
dictionnaire `{ba, cab, cb, cba}`, départ `acb`. Deux chemins atteignent
la longueur maximale 4 avec un mot final de longueur 2 :

- plus petit tuple : `acb → cab → cba → ba`
- plus grand tuple : `acb → cab → cba → cb`

La DP Python (et le modèle Lean) rendent le premier ; la lecture
« plus grand tuple » rendrait le second. L'instance existante de
`test_tie_break_lexicographique` (`{abc, ab, ac, a}`, `m=1`) distingue
aussi les deux lectures mais via l'oracle ; la Phase B ajoute ce cas
`m=2` en assertion explicite sur la suite concrète.

## 5. Vérification indépendante (environnement propre)

Environnement : copie fraîche des sources `lean/` (sans `.lake`) dans
un répertoire temporaire neuf ; versions : Lean 4.36.0
(commit `611c117b…`), Lake 5.0.0, Python 3.10.11. Étapes réellement
exécutées :

1. `lake exe cache get` — 9 116 fichiers Mathlib décompressés
   (cache local réutilisé : « No files to download » ; aucune
   reconstruction depuis les sources — surface déjà documentée,
   `docs/tcb.md` §2.3) ;
2. `lake build` — **build complet 18 266 jobs réussi**. Pendant
   l'audit, trois échecs transitoires de lecture d'`.olean`
   (`failed to read file … .olean.private`, modules tournants) ont été
   observés sous build parallèle ; à chaque fois, une relance a
   convergé sans aucune modification de source (classe de pannes
   déjà connue : verrous/antivirus sur fichiers ouverts) ;
3. `lake build mots_verifie` — réussi (27 388 jobs au total cumulé) ;
4. `lake env lean Mots/Axioms.lean` — 33 lignes, sortie **identique
   octet pour octet** à celle obtenue dans le dépôt ; aucun `sorryAx`,
   aucun `Lean.ofReduceBool` ;
5. `lake env lean --run Mots/Reference.lean` — les 3 exemples s'exécutent ;
6. binaire frais : `mots_verifie chien --dico clotures/chien.txt` → suite
   optimale en 6 opérations, code 0.

Aucune étape n'est déclarée vérifiée sans avoir été exécutée ; la
reconstruction Mathlib depuis les sources n'a **pas** été exécutée
(décision Phase 9 : cache conservé, risque documenté).

**Addendum (observation du run CI n°2).** Entre la Phase 9 et cet
audit, les commits des Phases 2–10 ont été poussés par l'utilisateur ;
le run n°2 (`49266991430`, sur `4bf41c7`) a tourné avec le workflow
épinglé : job `python` success complet ; job `lean` success jusqu'aux
exemples de référence, échec instantané à l'étape de comparaison —
même symptôme qu'au run n°1. Le diagnostic « `python` absent du job
Lean » (Phase 9) était **incomplet** : la cause commune, établie par
lecture de `tools/compare_lean.py`, est le chemin d'exécutable par
défaut codé en dur avec suffixe `.exe` (inexistant sous Linux →
« Exécutable introuvable » immédiat). Correctif : nom dépendant de la
plateforme, vérifié localement (18 mots, aucune divergence). Le run
n°3 post-correctif reste à observer après push.

## 6. Théorèmes examinés — synthèse

| Théorème | Énoncé (abrégé exact) | Hypothèses | Rôle | Dépendances | Verdict |
|---|---|---|---|---|---|
| `optimal` | `best` admissible + dominant, fuel `(insert start D).card−1` | aucune (∀ D, m, start) | théorème principal | `best_valid`, `best_dominates` | conforme (§2) |
| `best_valid` | `Reach` pour tout fuel | `D⊆S`, `vis⊆S`, `w∈S∩vis` | admissibilité de `best` | `step_of_mem_successorsL` | conforme |
| `best_dominates` | `Ge (best …) q` pour tout `Reach q` | idem + `vis.card+fuel=S.card` | domination | `mem_successorsL_of_step`, `foldl_ge_mem`, `ge_cons` | conforme |
| `optimal_longest` | longueur maximale | aucune | corollaire longueur | `optimal`, `Ge.length_le` | conforme |
| `stepB_iff` | test booléen ↔ relation `Step` | — | pont calculable/modèle | `isDel_iff`, `isSwp_iff` | conforme |
| `reach_iff_pathFrom` | `Reach` ↔ `PathFrom` | — | pont inductif/liste | `Reach.toPath`, `PathFrom.toReach` | conforme |
| `bestDP_eq_best` | égalité à carburant égal | aucune | pont DP↔`best` | `bestDP_optimal`, `optimal`, `ge_antisymm` | conforme (§3) |
| `bestDP_valid/dominates/optimal` | analogues pour `seg`/`full` | `SegInv`, cardinal | DP à état réduit | lemmes `segInv_*` | conforme (§3) |
| `optimal_spec` | optimalité sur `SpecPath` | `m ≤ \|start\|` | lecture spécification | `pathFrom_iff_specPath` | conforme (lu) |
| `optimal_strict` | idem + départ dans `D` | `m ≤ \|start\|`, `start ∈ D` | mode `--strict` (modèle) | `optimal_spec` | conforme (lu) |
| `optimal_spec_sigma` | `SpecPath` tout-`Σ`, tous mots `≥ m` | domaine + `Σ` | contrat d'entrée | `optimal_spec`, `Reach.sigmaWord`, `Reach.length_ge` | conforme |
| `mem_parseDict` | caractérisation de `parseDict` | — | contrat chargeur | `isSigmaWordB_eq_true` | conforme |
| `parseDict_subset_sigma/length_ge` | `Σ` et `≥ m` pour `parseDict` | — | domaine du parseur | `mem_parseDict` | conforme ; contrôle direct ajouté en Phase B |
| `isSigmaWordB_eq_true` | prédicat booléen ↔ `SigmaWord` | — | alphabet calculable | `simp` | conforme |
| `Main.isSigmaWord_eq_isSigmaWordB` | prédicat du binaire ↔ formalisé | — | pont I/O | `isSigmaWordB_eq_true` (à confirmer au contrôle) | conforme (lu) ; contrôle ajouté en Phase B |
| `verifier_sound` | accepté ⇒ `PathFrom` | — | contrôle du binaire | `chainOk_sound` | conforme |
| `chainOk_sound` | chaîne `stepB` ⇒ chaîne `Step` | — | brique de `verifier` | `stepB_iff` | conforme ; contrôle direct ajouté en Phase B |
| `sigma_lex_iff` | ordre `Char` ↔ ordre `Σ` | mots sur `Σ` | lexicographie | `char_lt_iff_val` | conforme |
| `eq_best_of_dominates` | unicité du résultat départagé | domaine | unicité D4 | `optimal` | conforme (lu) |
| cas limites (`best_short_start`, `best_empty_dict`, …) | `[start]` hors domaine / `D=∅` | `\|start\| < m` resp. — | états initiaux | `best_eq_self_of_no_successors` | conforme (lus) |

## 7. Corrections réalisées en Phase B (après présentation de cet audit)

Présentées après la Phase A (lecture seule), conformément à la mission ;
aucune n'a modifié un énoncé ni une preuve existants :

1. **Contrôle d'axiomes complété.** 20 commandes `#print axioms` ajoutées
   à `lean/Mots/Axioms.lean` (les 21 théorèmes du §1.2 moins le lemme-pont,
   qui vit hors bibliothèque) : nouveau total **53 contrôles directs**,
   sortie complète archivée dans `docs/audit-axiomes-sortie.txt`
   (régénérable par `lake env lean Mots/Axioms.lean` ; rejeu vérifié
   identique). Résultat : 53 lignes, axiomes standard uniquement —
   trois théorèmes n'utilisent que `[propext, Quot.sound]`
   (`isSigmaWordB_eq_true`, `mem_deletions_of_supOp`, `mem_swaps_of_intOp`),
   les exemples `decide` n'ajoutent rien au-delà du noyau ; aucun
   `sorryAx`, aucun `Lean.ofReduceBool`.
2. **Lemme-pont contrôlé.** `#print axioms isSigmaWord_eq_isSigmaWordB`
   ajouté dans `lean/Main.lean` (imprimé au build de l'exécutable) :
   `[propext, Classical.choice, Quot.sound]`. Total des contrôles directs
   dans le dépôt : **54**.
3. **D4 harmonisé** (documentation seule, sémantique inchangée) :
   la note de §6.2 attribue désormais explicitement la maximisation du
   tuple à l'ancienne v1 archivée et renvoie à la règle figée §10 ;
   les points ouverts « direction du départage » (§7 de la
   spécification, items correspondants) sont fermés au profit du plus
   petit tuple.
4. **Contre-exemple D4 épinglé** : test `test_tie_break_lexicographique_contre_exemple_min_max`
   (dictionnaire `{ba, cab, cb, cba}`, départ `acb`, `m=2`) asserte la
   suite concrète du plus petit tuple et son inégalité avec celle du
   plus grand tuple.
5. **Comptes documentaires corrigés** partout où un état courant est
   affirmé (`CERTIFICATION.md`, `docs/certification.md`,
   `docs/lean.md`, `docs/tcb.md`) : 53 + 1 contrôles directs, renvoi à
   la sortie archivée. Les mentions historiques datées (journaux de
   phases antérieures) sont inchangées.
6. **Revalidation** : `lake build` (18 266 jobs) et
   `lake build mots_verifie` réussis ; rejeu des axiomes identique à
   l'archive ; suite Python complète **160 tests OK**.

## 8. Résultats de compilation et de contrôle (récapitulatif chiffré)

- Dépôt : `lake build` 18 266 jobs, `lake build mots_verifie`,
  axiomes 33/33 standard, `Reference` 3 exemples exécutés.
- Environnement propre (§5) : mêmes résultats, sorties d'axiomes
  identiques ; échecs transitoires de lecture `.olean` relatés.
- Falsification : 458 752 cas Lean (`best` = brute-force = `bestDP`),
  200 cas Python vs oracle (Phase 10), contre-exemple D4 exhibé (§4).
- Suite Python : 159 tests OK avant Phase B (inchangée par l'audit,
  aucun code applicatif touché en Phase A).
