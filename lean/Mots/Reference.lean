import Mots.Search

/-!
# Algorithme de référence exécutable (petits dictionnaires)

Ce fichier relie le modèle formel à des exemples concrets, comparables aux
sorties de `mots.py`. Il ne fait aucune preuve supplémentaire : la preuve
d'optimalité est dans `Mots/Search.lean`.

Exécution : `lake env lean --run Mots/Reference.lean`
-/

namespace Mots

/-- Convertit une chaîne en mot (liste de caractères). -/
def parseWord (s : String) : Word := s.toList

/-- Convertit un mot en chaîne, pour l'affichage. -/
def showWord (w : Word) : String := String.ofList w

/-- Construit un dictionnaire à partir d'une liste de chaînes (calculable). -/
def dictOf (ss : List String) : Finset Word :=
  ss.foldl (fun acc s => insert (parseWord s) acc) ∅

/-- Suite optimale pour un dictionnaire jouet et une longueur minimale. -/
def optimalFor (words : List String) (start : String) (m : Nat := 2) : List String :=
  let D := dictOf words
  let s := parseWord start
  let S := insert s D
  (best D m (S.card - 1) s {s}).map showWord

/-- Cas pathologique historique : `abac` a une classe d'anagrammes de 4 mots ;
l'ancienne version gloutonne manquait l'optimum. Ici l'optimum fait 4 mots. -/
def exemple1 : List String := optimalFor ["aabc", "abac", "baac", "baca"] "abac" 1

/-- Exemple du sujet (sous-dictionnaire réduit à la suite trouvée). -/
def exemple2 : List String :=
  optimalFor ["chien", "chine", "cine", "nice", "nie", "ne", "en"] "chien" 2

/-- Départage D4 : entre deux suites de même longueur, la plus petite
lexicographiquement est choisie (« ab » avant « ac »). -/
def exemple3 : List String := optimalFor ["abc", "ab", "ac", "a"] "abc" 1

/-- Assertions prouvées par réduction (`decide`, sans `native_decide`) : si
l'algorithme régresse, la compilation échoue. -/
theorem exemple1_eq : exemple1 = ["abac", "aabc", "baac", "baca"] := by decide
theorem exemple2_eq :
    exemple2 = ["chien", "chine", "cine", "nice", "nie", "ne", "en"] := by decide
theorem exemple3_eq : exemple3 = ["abc", "ab", "a"] := by decide

def main : IO Unit := do
  IO.println s!"exemple1 (abac, min=1) : {String.intercalate " > " exemple1}"
  IO.println s!"exemple2 (chien, min=2) : {String.intercalate " > " exemple2}"
  IO.println s!"exemple3 (abc, min=1) : {String.intercalate " > " exemple3}"

end Mots

def main : IO Unit := Mots.main
