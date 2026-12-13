import Mots.Search

/-!
# Vérification croisée avec `mots.py`

Ce programme exécute l'algorithme **formellement vérifié** (`Mots.best`) et
affiche la suite optimale. On la compare aux sorties de `mots.py`.

Exécution (depuis le dossier `lean/`) :

    lake env lean --run Check.lean chien
    lake env lean --run Check.lean porte
    lake env lean --run Check.lean amuserais

Par défaut, le dictionnaire utilisé est `clotures/<mot>.txt` : la clôture
atteignable depuis `<mot>`, engendrée par `python tools/closure.py`. Un chemin
admissible ne quitte jamais cette clôture, donc l'optimum est préservé.

Pour utiliser un autre fichier (par exemple le dictionnaire complet) :

    $env:MOTS_DICO = "../mots_fr.txt"
    lake env lean --run Check.lean chien

Attention : le chargement des 85 574 mots dans un `Finset` prend environ
12 minutes (insertion quadratique), et la recherche y est plus lente. La
clôture est la méthode recommandée.
-/

open Mots

/-- Affiche un mot. -/
def showWord (w : Word) : String := String.ofList w

/-- Charge un dictionnaire (un mot par ligne). -/
def loadDict (path : String) : IO (Finset Word) := do
  let content ← IO.FS.readFile path
  let mut acc : Finset Word := ∅
  for line in content.splitOn "\n" do
    let t := line.trimAscii.toString
    if t ≠ "" then
      acc := insert t.toList acc
  return acc

/-- Suite optimale calculée par le modèle Lean. -/
def run (D : Finset Word) (start : String) (m : Nat) : List String :=
  let s := start.toList
  let S := insert s D
  (best D m (S.card - 1) s {s}).map showWord

def main (args : List String) : IO Unit := do
  let mot := args.head?.getD "chien"
  let dico := (← IO.getEnv "MOTS_DICO").getD s!"clotures/{mot}.txt"
  let D ← loadDict dico
  IO.println s!"dictionnaire : {D.card} mots ({dico})"
  let t0 ← IO.monoMsNow
  let r := run D mot 2
  let t1 ← IO.monoMsNow
  IO.println s!"{mot} : {String.intercalate " > " r}  ({r.length} mots, {t1 - t0} ms)"
