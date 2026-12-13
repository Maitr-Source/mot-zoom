import Lake
open Lake DSL

package «mots» where

-- Mathlib est épinglé à la version correspondant exactement à la toolchain
-- (voir `lean-toolchain`). Changer l'un sans l'autre casse la compilation.
require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.36.0"

@[default_target]
lean_lib «Mots» where

/-- Exécutable natif dont le moteur est `Mots.best` (Niveau B). -/
lean_exe «mots_verifie» where
  root := `Main
