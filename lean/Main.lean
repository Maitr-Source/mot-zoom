import Mots.Search
import Mots.Verify

/-!
# `mots_verifie` — exécutable natif du cœur prouvé

Ce programme est le **Niveau B** du plan : le moteur de recherche est
exactement `Mots.best`, la fonction dont la validité et l'optimalité sont
prouvées dans `Mots/Search.lean`. Le compilateur Lean en produit un binaire
natif ; aucune réimplémentation du calcul n'est faite ici.

Ce qui reste hors de la preuve (couche « de confiance ») :

* le chargement du fichier (lecture, découpage des lignes, `trimAscii`) ;
* l'analyse des arguments ;
* l'affichage.

La suite calculée est **revérifiée à l'exécution** (`verifier`) : départ,
absence de répétition, cible dans le dictionnaire, longueur minimale,
transitions successives. Un échec de ce contrôle fait sortir avec le code 3.

Compilation (depuis `lean/`) :

    lake build mots_verifie

Exécution :

    ./.lake/build/bin/mots_verifie chien
    ./.lake/build/bin/mots_verifie chien --dico clotures/chien.txt
    ./.lake/build/bin/mots_verifie chien --dico ../mots_fr.txt --min 2

Le dictionnaire complet fait 85 574 mots : le chargement dans un `Finset` est
quadratique (~12 min). Pour un mot donné, passer la clôture atteignable
(`python tools/closure.py`) donne le même optimum et s'exécute en millisecondes.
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

/-- Options de la ligne de commande. -/
structure Options where
  mot : String := ""
  dico : String := "../mots_fr.txt"
  minLen : Nat := 2
  strict : Bool := false
  deriving Repr

/-- Analyse des arguments : `mot`, `--dico F`, `--min N`, `--strict`. -/
def parseArgs (args : List String) : Except String Options :=
  let rec go : List String → Options → Except String Options
    | [], o => .ok o
    | "--dico" :: f :: rest, o => go rest { o with dico := f }
    | "--min" :: n :: rest, o =>
        match n.toNat? with
        | some k => go rest { o with minLen := k }
        | none => .error s!"valeur invalide pour --min : {n}"
    | "--strict" :: rest, o => go rest { o with strict := true }
    | "--aide" :: _, _ =>
        .error "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
    | "-h" :: _, _ =>
        .error "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
    | a :: rest, o =>
        if o.mot.isEmpty then go rest { o with mot := a }
        else .error s!"argument inattendu : {a}"
  go args {}

/-- Point d'entrée. -/
def main (args : List String) : IO Unit := do
  match parseArgs args with
  | .error e =>
      IO.eprintln e
      IO.eprintln "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
      IO.Process.exit 2
  | .ok o =>
      let start := o.mot.toList
      let D ← loadDict o.dico
      if o.strict && start ∉ D then
        IO.eprintln s!"« {o.mot} » est absent du dictionnaire (option --strict)."
        IO.Process.exit 2
      IO.println s!"Dictionnaire : {o.dico} ({D.card} mots)"
      IO.println s!"Mot de depart : « {o.mot} » ({start.length} lettres)"
      if start.length < o.minLen then
        IO.println s!"Mot hors domaine : sa longueur ({start.length}) est inferieure a la longueur minimale demandee ({o.minLen})."
        return
      let S := insert start D
      let t0 ← IO.monoMsNow
      let r := best D o.minLen (S.card - 1) start {start}
      let t1 ← IO.monoMsNow
      if verifier D o.minLen start r then
        IO.println ""
        let mut i : Nat := 1
        for w in r do
          IO.println s!"  {i}. {showWord w}"
          i := i + 1
        let dernier := (r.reverse.head?).getD []
        IO.println ""
        IO.println s!"Resultat : {r.length - 1} operation(s), de « {o.mot} » a « {showWord dernier} » ({dernier.length} lettre(s))."
        IO.println s!"Suite optimale exacte (aucun budget, aucun resultat tronque). [{t1 - t0} ms]"
      else
        IO.eprintln "ERREUR : la suite calculee n'est pas admissible."
        IO.Process.exit 3
