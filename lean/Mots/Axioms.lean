import Mots.Reference
import Mots.Verify
import Mots.DP
import Mots.Spec

/-!
# Contrôle des axiomes

`#print axioms` liste tout ce dont dépendent les théorèmes. Une preuve
complète ne doit dépendre que des axiomes standard de Lean/Mathlib
(`propext`, `Classical.choice`, `Quot.sound`) — jamais de `sorryAx`.

Exécution : `lake env lean Mots/Axioms.lean`
-/

#print axioms Mots.stepB_iff
#print axioms Mots.reach_iff_pathFrom
#print axioms Mots.Reach.nodup
#print axioms Mots.Reach.length_ge
#print axioms Mots.better_trichotomy
#print axioms Mots.ge_cons
#print axioms Mots.foldl_ge_mem
#print axioms Mots.best_valid
#print axioms Mots.best_dominates
#print axioms Mots.optimal
#print axioms Mots.optimal_longest
#print axioms Mots.verifier_sound
#print axioms Mots.chainOk_complete
#print axioms Mots.verifier_complete
#print axioms Mots.ge_antisymm
#print axioms Mots.bestDP_valid
#print axioms Mots.bestDP_dominates
#print axioms Mots.bestDP_optimal
#print axioms Mots.bestDP_eq_best
#print axioms Mots.pathFrom_iff_specPath
#print axioms Mots.optimal_spec
#print axioms Mots.optimal_strict
#print axioms Mots.eq_best_of_dominates
#print axioms Mots.Reach.sigmaWord
#print axioms Mots.sigma_lex_iff
#print axioms Mots.step_length_le
#print axioms Mots.best_eq_self_of_no_successors
#print axioms Mots.best_short_start
#print axioms Mots.best_short_start_canonical
#print axioms Mots.bestDP_short_start_canonical
#print axioms Mots.pathFrom_short_start_eq
#print axioms Mots.best_empty_dict
#print axioms Mots.isSigmaWordB_eq_true
#print axioms Mots.mem_parseDict
#print axioms Mots.optimal_spec_sigma

/-! ## Ajouts de l'audit contradictoire des preuves (2026-12-14)

Théorèmes importants précédemment non contrôlés directement
(inventaire : `docs/audit-mathematique-preuves.md` §1). Total des
contrôles directs dans ce fichier : 55, plus 2 dans `lean/Main.lean`
(`isSigmaWord_eq_isSigmaWordB`, `verifier_best_canonical`, hors
bibliothèque). -/

#print axioms Mots.parseDict_subset_sigma
#print axioms Mots.parseDict_length_ge
#print axioms Mots.chainOk_sound
#print axioms Mots.sigmaWord_tail
#print axioms Mots.mem_successors
#print axioms Mots.mem_deletions_of_supOp
#print axioms Mots.mem_swaps_of_intOp
#print axioms Mots.step_of_mem_successorsL
#print axioms Mots.mem_successorsL_of_step
#print axioms Mots.mem_swapSuccs
#print axioms Mots.mem_delSuccs
#print axioms Mots.step_length_cases
#print axioms Mots.segInv_self
#print axioms Mots.segInv_insert_swap
#print axioms Mots.segInv_del
#print axioms Mots.segInv_notMem_full_of_swap
#print axioms Mots.segInv_notMem_full_of_del
#print axioms Mots.exemple1_eq
#print axioms Mots.exemple2_eq
#print axioms Mots.exemple3_eq
