import Mots.Basic

/-!
# Contrôle d'admissibilité exécutable

`verifier` est le contrôle utilisé par l'exécutable `mots_verifie` avant
d'afficher une suite. Il est volontairement simple : départ, absence de
répétition, puis transitions successives testées par `stepB`.

Le théorème `verifier_sound` établit que ce contrôle **n'accepte que des
suites admissibles** : si `verifier` renvoie `true`, la suite satisfait
`PathFrom`. C'est une garantie sur le contrôle lui-même ; l'optimalité de la
suite, elle, est établie par `Mots.optimal`.
-/

namespace Mots

/-- Vérifie les transitions successives d'une suite. -/
def chainOk (D : Finset Word) (m : Nat) : List Word → Bool
  | a :: b :: rest => stepB D m a b && chainOk D m (b :: rest)
  | _ => true

/-- Vérifie que `r` est une suite admissible depuis `start`.

On teste le départ, l'absence de répétition, l'appartenance des mots suivants
à `D` avec la longueur minimale, puis les transitions. -/
def verifier (D : Finset Word) (m : Nat) (start : Word) (r : List Word) : Bool :=
  match r with
  | [] => false
  | w :: rest =>
      (w == start) &&
      decide r.Nodup &&
      rest.all (fun x => decide (x ∈ D) && decide (m ≤ x.length)) &&
      chainOk D m r

/-- `chainOk` implique la chaîne des transitions au sens de `Step`. -/
theorem chainOk_sound {D : Finset Word} {m : Nat} :
    ∀ {l : List Word}, chainOk D m l = true → l.IsChain (Step D m)
  | [], _ => List.IsChain.nil
  | [_], _ => List.IsChain.singleton _
  | a :: b :: rest, h => by
      simp only [chainOk, Bool.and_eq_true] at h
      obtain ⟨hab, hrest⟩ := h
      exact List.IsChain.cons_cons (stepB_iff.mp hab) (chainOk_sound hrest)

/-- **Correction du contrôle** : une suite acceptée par `verifier` est
admissible au sens de `PathFrom`. -/
theorem verifier_sound {D : Finset Word} {m : Nat} {start : Word} {r : List Word}
    (h : verifier D m start r = true) :
    PathFrom D m {start} start r := by
  cases r with
  | nil => simp [verifier] at h
  | cons w rest =>
      simp only [verifier, Bool.and_eq_true, decide_eq_true_eq] at h
      obtain ⟨⟨⟨hws, hnodup⟩, _hall⟩, hchain⟩ := h
      have hw : w = start := beq_iff_eq.mp hws
      subst w
      have hnotmem : start ∉ rest := (List.nodup_cons.mp hnodup).1
      refine ⟨Finset.mem_singleton_self _, rfl, hnodup, ?_, chainOk_sound hchain⟩
      intro x hx
      have hxstart : x ≠ start := by
        intro hxs
        exact hnotmem (hxs ▸ hx)
      simpa [Finset.mem_singleton] using hxstart

end Mots
