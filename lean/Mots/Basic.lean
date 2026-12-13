import Mathlib

/-!
# Modèle formel du jeu de mots

Un mot est une liste de caractères. On ne formalise ici que les deux
opérations et la relation de transition ; l'alphabet `a-z`, la normalisation
Unicode et le dictionnaire relèvent de l'implémentation (voir
`docs/trust-boundary.md`).

Tout est en Lean 4 + Mathlib, sans axiome ajouté.
-/

namespace Mots

/-- Un mot est une suite de caractères. -/
abbrev Word := List Char

/-- Retire le caractère d'indice `i` (hors bornes : ne retire rien). -/
def delAt (w : Word) (i : Nat) : Word := w.take i ++ w.drop (i + 1)

/-- Échange les caractères d'indices `i` et `j` (hors bornes : caractère `'a'`). -/
def swp (w : Word) (i j : Nat) : Word :=
  (w.set i (w.getD j 'a')).set j (w.getD i 'a')

/-- Suppression pure : `b` s'obtient en retirant exactement une lettre de `a`. -/
def SupOp (a b : Word) : Prop := ∃ i, i < a.length ∧ b = delAt a i

/-- Interversion pure : `b` s'obtient en échangeant deux positions distinctes
portant des lettres distinctes. -/
def IntOp (a b : Word) : Prop :=
  ∃ i j, i < j ∧ j < a.length ∧ a.getD i 'a' ≠ a.getD j 'a' ∧ b = swp a i j

/-- Relation de transition : exactement une opération, et le mot obtenu est
dans le dictionnaire `D` avec une longueur au moins `m`. Le mot de départ,
lui, n'a pas besoin d'être dans `D` (c'est `--strict` côté Python). -/
def Step (D : Finset Word) (m : Nat) (a b : Word) : Prop :=
  (SupOp a b ∨ IntOp a b) ∧ b ∈ D ∧ m ≤ b.length

/-! ## Longueurs -/

theorem delAt_length {w : Word} {i : Nat} (h : i < w.length) :
    (delAt w i).length = w.length - 1 := by
  have hmin : min i w.length = i := Nat.min_eq_left (le_of_lt h)
  simp only [delAt, List.length_append, List.length_take, List.length_drop, hmin]
  omega

theorem swp_length {w : Word} {i j : Nat} (_hi : i < w.length) (_hj : j < w.length) :
    (swp w i j).length = w.length := by
  simp [swp]

/-! ## Version calculable de la relation de transition

L'algorithme est destiné à être exécuté (`#eval`, `lake env lean --run`), on
dispose donc d'une version `Bool` de `Step`, et l'on prouve qu'elle coïncide
exactement avec la relation.
-/

/-- Test calculable de `SupOp`. -/
def isDel (a b : Word) : Bool :=
  (List.range a.length).any (fun i => b == delAt a i)

/-- Test calculable de `IntOp`. -/
def isSwp (a b : Word) : Bool :=
  (List.range a.length).any fun i =>
    (List.range a.length).any fun j =>
      decide (i < j) && decide (a.getD i 'a' ≠ a.getD j 'a') && (swp a i j == b)

/-- Test calculable de `Step`. -/
def stepB (D : Finset Word) (m : Nat) (a b : Word) : Bool :=
  (isDel a b || isSwp a b) && decide (b ∈ D) && decide (m ≤ b.length)

theorem isDel_iff {a b : Word} : isDel a b = true ↔ SupOp a b := by
  simp only [isDel, SupOp, List.any_eq_true, List.mem_range, beq_iff_eq]

theorem isSwp_iff {a b : Word} : isSwp a b = true ↔ IntOp a b := by
  simp only [isSwp, IntOp, List.any_eq_true, List.mem_range, Bool.and_eq_true,
    decide_eq_true_eq, beq_iff_eq]
  constructor
  · rintro ⟨i, -, j, hj, hij, rfl⟩
    exact ⟨i, j, hij.1, by omega, hij.2, rfl⟩
  · rintro ⟨i, j, hij, hj, hne, rfl⟩
    exact ⟨i, by omega, j, hj, ⟨hij, hne⟩, rfl⟩

theorem stepB_iff {D : Finset Word} {m : Nat} {a b : Word} :
    stepB D m a b = true ↔ Step D m a b := by
  simp only [stepB, Step, Bool.and_eq_true, Bool.or_eq_true, decide_eq_true_eq,
    isDel_iff, isSwp_iff]
  constructor
  · rintro ⟨⟨h | h, hb⟩, hm⟩
    · exact ⟨Or.inl h, hb, hm⟩
    · exact ⟨Or.inr h, hb, hm⟩
  · rintro ⟨h, hb, hm⟩
    cases h with
    | inl h => exact ⟨⟨Or.inl h, hb⟩, hm⟩
    | inr h => exact ⟨⟨Or.inr h, hb⟩, hm⟩

/-- Successeurs d'un mot : les mots de `D` atteignables en une transition. -/
def successors (D : Finset Word) (m : Nat) (w : Word) : Finset Word :=
  D.filter (fun v => stepB D m w v)

theorem mem_successors {D : Finset Word} {m : Nat} {w v : Word} :
    v ∈ successors D m w ↔ v ∈ D ∧ Step D m w v := by
  simp only [successors, Finset.mem_filter, stepB_iff]

/-! ## Chemins admissibles

Deux présentations équivalentes de la notion de « suite de mots valides » :

* `PathFrom` est la spécification directe, en forme de liste : le chemin
  commence au mot `w`, tous ses mots sont deux à deux distincts, aucun mot
  après le premier n'a déjà été visité, et deux mots consécutifs sont reliés
  par une transition ;
* `Reach` est la même chose, écrite de façon inductive : c'est la forme
  utilisée pour l'induction dans la preuve d'optimalité.

L'équivalence est prouvée (`Reach.toPath`, `PathFrom.toReach`).
-/

/-- Spécification « liste » d'un chemin admissible depuis l'état `(vis, w)`.

`w ∈ vis` rappelle que l'état courant est toujours un mot déjà visité (côté
Python, `vus` contient toujours le mot courant). -/
def PathFrom (D : Finset Word) (m : Nat) (vis : Finset Word) (w : Word)
    (q : List Word) : Prop :=
  w ∈ vis ∧ q.head? = some w ∧ q.Nodup ∧ (∀ x ∈ q.tail, x ∉ vis) ∧ q.IsChain (Step D m)

/-- Version inductive de `PathFrom`. -/
inductive Reach (D : Finset Word) (m : Nat) : Finset Word → Word → List Word → Prop where
  | stop {vis : Finset Word} {w : Word} (hw : w ∈ vis) :
      Reach D m vis w [w]
  | more {vis : Finset Word} {w v : Word} {rest : List Word}
      (hw : w ∈ vis) (hstep : Step D m w v) (hv : v ∉ vis)
      (hr : Reach D m (insert v vis) v rest) :
      Reach D m vis w (w :: rest)

/-! ### Lemmes sur `Reach` -/

theorem Reach.head {D : Finset Word} {m : Nat} {vis : Finset Word} {w : Word}
    {q : List Word} (h : Reach D m vis w q) : q.head? = some w := by
  induction h with
  | stop _ => rfl
  | more _ _ _ _ => rfl

/-- Tous les mots d'un chemin appartiennent à `insert w D` : le départ, ou le
dictionnaire. -/
theorem Reach.mem {D : Finset Word} {m : Nat} {vis : Finset Word} {w : Word}
    {q : List Word} (h : Reach D m vis w q) : ∀ x ∈ q, x ∈ insert w D := by
  induction h with
  | @stop vis w hw =>
      intro x hx
      rw [List.mem_singleton] at hx
      subst hx
      exact Finset.mem_insert_self _ _
  | @more vis w v rest hw hstep hv hr ih =>
      intro x hx
      rw [List.mem_cons] at hx
      rcases hx with rfl | hx
      · exact Finset.mem_insert_self _ _
      · rcases Finset.mem_insert.mp (ih x hx) with rfl | hxD
        · exact Finset.mem_insert_of_mem hstep.2.1
        · exact Finset.mem_insert_of_mem hxD

/-- Invariant de « déjà visité » : tout mot du chemin, sauf le premier, est
hors de `vis`. -/
theorem Reach.tail_notMem {D : Finset Word} {m : Nat} {vis : Finset Word} {w : Word}
    {q : List Word} (h : Reach D m vis w q) : ∀ x ∈ q.tail, x ∉ vis := by
  induction h with
  | stop _ => intro x hx; simp at hx
  | @more vis w v rest hw hstep hv hr ih =>
      intro x hx
      cases rest with
      | nil => cases hr
      | cons y ys =>
          have hy : y = v := by simpa using Reach.head hr
          subst hy
          simp only [List.tail_cons, List.mem_cons] at hx
          rcases hx with rfl | hx
          · exact hv
          · exact fun hxv => ih x hx (Finset.mem_insert_of_mem hxv)

/-- Les mots d'un chemin sont deux à deux distincts. -/
theorem Reach.nodup {D : Finset Word} {m : Nat} {vis : Finset Word} {w : Word}
    {q : List Word} (h : Reach D m vis w q) : q.Nodup := by
  induction h with
  | stop _ => simp
  | @more vis w v rest hw hstep hv hr ih =>
      cases rest with
      | nil => cases hr
      | cons y ys =>
          have hy : y = v := by simpa using Reach.head hr
          subst hy
          refine List.nodup_cons.mpr ⟨?_, ih⟩
          intro hwmem
          rw [List.mem_cons] at hwmem
          rcases hwmem with h | h
          · exact hv (h ▸ hw)
          · exact (Reach.tail_notMem hr w h) (Finset.mem_insert_of_mem hw)

/-- Le long d'un chemin, tout mot après le premier a une longueur au moins `m`.
C'est la condition `m ≤ b.length` de `Step`, rendue explicite. -/
theorem Reach.length_ge {D : Finset Word} {m : Nat} {vis : Finset Word} {w : Word}
    {q : List Word} (h : Reach D m vis w q) : ∀ x ∈ q.tail, m ≤ x.length := by
  induction h with
  | stop _ => intro x hx; simp at hx
  | @more vis w v rest hw hstep hv hr ih =>
      intro x hx
      cases rest with
      | nil => cases hr
      | cons y ys =>
          have hy : y = v := by simpa using Reach.head hr
          subst hy
          simp only [List.tail_cons, List.mem_cons] at hx
          rcases hx with rfl | hx
          · exact hstep.2.2
          · exact ih x hx

/-- Un chemin inductif est un chemin au sens de la spécification. -/
theorem Reach.toPath {D : Finset Word} {m : Nat} {vis : Finset Word} {w : Word}
    {q : List Word} (h : Reach D m vis w q) : PathFrom D m vis w q := by
  induction h with
  | stop hw => exact ⟨hw, rfl, by simp, by simp, by simp⟩
  | @more vis w v rest hw hstep hv hr ih =>
      obtain ⟨-, hhead, -, -, hchain⟩ := ih
      refine ⟨hw, rfl, Reach.nodup (Reach.more hw hstep hv hr), ?_, ?_⟩
      · exact Reach.tail_notMem (Reach.more hw hstep hv hr)
      · -- `rest = v :: rest'`
        cases rest with
        | nil => cases hr
        | cons y ys =>
            have hy : y = v := by simpa using hhead
            subst hy
            exact List.IsChain.cons_cons hstep hchain

/-- Réciproque : tout chemin au sens de la spécification est un chemin
inductif. -/
theorem PathFrom.toReach {D : Finset Word} {m : Nat} :
    ∀ {vis : Finset Word} {w : Word} {q : List Word},
      PathFrom D m vis w q → Reach D m vis w q
  | _, _, [], h => by
      obtain ⟨-, hhead, -⟩ := h
      simp at hhead
  | _, w, [a], h => by
      obtain ⟨hw, hhead, -⟩ := h
      have ha : a = w := by simpa using hhead
      subst a
      exact Reach.stop hw
  | vis, w, a :: v :: rest, h => by
      obtain ⟨hw, hhead, hnodup, htail, hchain⟩ := h
      have haw : a = w := by simpa using hhead
      subst a
      have hnodup' : (v :: rest).Nodup := (List.nodup_cons.mp hnodup).2
      have hstep : Step D m w v := (List.isChain_cons_cons.mp hchain).1
      have hchain' : (v :: rest).IsChain (Step D m) :=
        (List.isChain_cons_cons.mp hchain).2
      have hv : v ∉ vis := htail v (by simp)
      have hv_tail : ∀ x ∈ rest, x ∉ insert v vis := by
        intro x hx
        have hxvis : x ∉ vis := htail x (by simp [hx])
        have hxv : x ≠ v := fun h => (List.nodup_cons.mp hnodup').1 (h ▸ hx)
        intro hxins
        rcases Finset.mem_insert.mp hxins with h | h
        · exact hxv h
        · exact hxvis h
      have hr : Reach D m (insert v vis) v (v :: rest) :=
        PathFrom.toReach ⟨Finset.mem_insert_self _ _, rfl, hnodup', hv_tail, hchain'⟩
      exact Reach.more hw hstep hv hr

/-- Équivalence entre les deux présentations. -/
theorem reach_iff_pathFrom {D : Finset Word} {m : Nat} {vis : Finset Word}
    {w : Word} {q : List Word} : Reach D m vis w q ↔ PathFrom D m vis w q :=
  ⟨Reach.toPath, PathFrom.toReach⟩

end Mots
