import Mots.Reference
import Mots.Verify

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
