import Mots.Basic

/-!
# Ordre de préférence sur les suites (départage D4)

On préfère, dans l'ordre :

1. la suite la plus **longue** (`length`) ;
2. à longueur égale, celle dont le **dernier mot est le plus court** ;
3. à égalité, la plus **petite** au sens lexicographique.

`Better a b` : « `a` est strictement préférée à `b` ».
`Ge a b` : « `a` est au moins aussi bonne que `b` ».

C'est un ordre strict total (`better_trichotomy`), donc la mémoïsation et le
choix glouton de l'algorithme sont licites.
-/

namespace Mots

/-- Longueur du dernier mot (0 pour la suite vide, cas sans intérêt ici). -/
def lastLen (q : List Word) : Nat := (q.getLastD []).length

/-- `a` est strictement préférée à `b`. -/
abbrev Better (a b : List Word) : Prop :=
  a.length > b.length ∨
  (a.length = b.length ∧ lastLen a < lastLen b) ∨
  (a.length = b.length ∧ lastLen a = lastLen b ∧ a < b)

/-- `a` est au moins aussi bonne que `b`. -/
abbrev Ge (a b : List Word) : Prop := a = b ∨ Better a b

theorem lastLen_cons {w : Word} {a : List Word} (ha : a ≠ []) :
    lastLen (w :: a) = lastLen a := by
  cases a with
  | nil => exact absurd rfl ha
  | cons _ _ => rfl

theorem better_irrefl (a : List Word) : ¬ Better a a := by
  rintro (h | ⟨-, h⟩ | ⟨-, -, h⟩)
  · exact Nat.lt_irrefl _ h
  · exact Nat.lt_irrefl _ h
  · exact lt_irrefl a h

theorem better_asymm {a b : List Word} (h : Better a b) : ¬ Better b a := by
  rintro (h' | ⟨h', h''⟩ | ⟨h', h'', h'''⟩)
  · rcases h with h1 | ⟨h1, -⟩ | ⟨h1, -, -⟩ <;> omega
  · rcases h with h1 | ⟨h1, h2⟩ | ⟨h1, h2, -⟩ <;> omega
  · rcases h with h1 | ⟨h1, h2⟩ | ⟨h1, h2, h3⟩
    · omega
    · omega
    · exact absurd h3 (not_lt.mpr (le_of_lt h'''))

theorem better_trans {a b c : List Word} (hab : Better a b) (hbc : Better b c) :
    Better a c := by
  rcases hab with hab | ⟨hab, hab'⟩ | ⟨hab, hab', hab''⟩ <;>
    rcases hbc with hbc | ⟨hbc, hbc'⟩ | ⟨hbc, hbc', hbc''⟩
  · exact Or.inl (by omega)
  · exact Or.inl (by omega)
  · exact Or.inl (by omega)
  · exact Or.inl (by omega)
  · exact Or.inr (Or.inl ⟨by omega, by omega⟩)
  · exact Or.inr (Or.inl ⟨by omega, by omega⟩)
  · exact Or.inl (by omega)
  · exact Or.inr (Or.inl ⟨by omega, by omega⟩)
  · exact Or.inr (Or.inr ⟨by omega, by omega, lt_trans hab'' hbc''⟩)

theorem better_trichotomy (a b : List Word) : Better a b ∨ a = b ∨ Better b a := by
  rcases lt_trichotomy a.length b.length with h | h | h
  · exact Or.inr (Or.inr (Or.inl h))
  · rcases lt_trichotomy (lastLen a) (lastLen b) with h' | h' | h'
    · exact Or.inl (Or.inr (Or.inl ⟨h, h'⟩))
    · rcases lt_trichotomy a b with h'' | h'' | h''
      · exact Or.inl (Or.inr (Or.inr ⟨h, h', h''⟩))
      · exact Or.inr (Or.inl h'')
      · exact Or.inr (Or.inr (Or.inr (Or.inr ⟨h.symm, h'.symm, h''⟩)))
    · exact Or.inr (Or.inr (Or.inr (Or.inl ⟨h.symm, h'⟩)))
  · exact Or.inl (Or.inl h)

/-- Une suite au moins aussi bonne n'est pas plus courte. -/
theorem Ge.length_le {a b : List Word} (h : Ge a b) : b.length ≤ a.length := by
  rcases h with rfl | h
  · exact le_rfl
  · rcases h with h | ⟨h, -⟩ | ⟨h, -, -⟩
    · exact le_of_lt h
    · exact le_of_eq h.symm
    · exact le_of_eq h.symm

theorem ge_of_not_better {a b : List Word} (h : ¬ Better b a) : Ge a b := by
  rcases better_trichotomy a b with h' | h' | h'
  · exact Or.inr h'
  · exact Or.inl h'
  · exact absurd h' h

theorem ge_trans {a b c : List Word} (hab : Ge a b) (hbc : Ge b c) : Ge a c := by
  rcases hab with rfl | hab
  · exact hbc
  · rcases hbc with rfl | hbc
    · exact Or.inr hab
    · exact Or.inr (better_trans hab hbc)

/-- Choix du meilleur des deux. En cas d'égalité exacte, garde `a`. -/
def pick (a b : List Word) : List Word := if Better b a then b else a

theorem pick_eq_left {a b : List Word} (h : ¬ Better b a) : pick a b = a := by
  simp [pick, h]

theorem pick_eq_right {a b : List Word} (h : Better b a) : pick a b = b := by
  simp [pick, h]

theorem pick_is_left_or_right (a b : List Word) : pick a b = a ∨ pick a b = b := by
  by_cases h : Better b a
  · exact Or.inr (pick_eq_right h)
  · exact Or.inl (pick_eq_left h)

theorem ge_pick_left (a b : List Word) : Ge (pick a b) a := by
  by_cases h : Better b a
  · rw [pick_eq_right h]
    exact Or.inr h
  · rw [pick_eq_left h]
    exact Or.inl rfl

theorem ge_pick_right (a b : List Word) : Ge (pick a b) b := by
  by_cases h : Better b a
  · rw [pick_eq_right h]
    exact Or.inl rfl
  · rw [pick_eq_left h]
    exact ge_of_not_better h

/-- Comparer deux suites non vides qui commencent par le même mot : le préfixe
commun ne change rien au départage. -/
theorem better_cons_cons {w : Word} {a b : List Word} (hb : b ≠ []) :
    Better (w :: a) (w :: b) ↔ Better a b := by
  obtain ⟨y, ys, rfl⟩ := List.exists_cons_of_ne_nil hb
  cases a with
  | nil =>
      have h1 : ¬ Better [w] (w :: y :: ys) := by
        rintro (h | ⟨h, -⟩ | ⟨h, -⟩) <;>
          (simp only [List.length_cons, List.length_nil] at h; omega)
      have h2 : ¬ Better ([] : List Word) (y :: ys) := by
        rintro (h | ⟨h, -⟩ | ⟨h, -⟩) <;>
          (simp only [List.length_cons, List.length_nil] at h; omega)
      simp [h1, h2]
  | cons x xs =>
      constructor
      · rintro (h | ⟨h, h'⟩ | ⟨h, h', h''⟩)
        · exact Or.inl (by simp only [List.length_cons] at h ⊢; omega)
        · exact Or.inr (Or.inl ⟨by simp only [List.length_cons] at h ⊢; omega, h'⟩)
        · exact Or.inr (Or.inr ⟨by simp only [List.length_cons] at h ⊢; omega, h',
            List.lex_cons_iff.mp h''⟩)
      · rintro (h | ⟨h, h'⟩ | ⟨h, h', h''⟩)
        · exact Or.inl (by simp only [List.length_cons] at h ⊢; omega)
        · exact Or.inr (Or.inl ⟨by simp only [List.length_cons] at h ⊢; omega, h'⟩)
        · exact Or.inr (Or.inr ⟨by simp only [List.length_cons] at h ⊢; omega, h',
            List.lex_cons_iff.mpr h''⟩)

/-- Ajouter un même mot en tête ne change pas la comparaison. -/
theorem ge_cons {w : Word} {a b : List Word} : Ge a b → Ge (w :: a) (w :: b) := by
  rintro (rfl | h)
  · exact Or.inl rfl
  · rcases h with h | ⟨h, h'⟩ | ⟨h, h', h''⟩
    · exact Or.inr (Or.inl (by simp only [List.length_cons]; omega))
    · cases b with
      | nil =>
          have ha : a = [] := List.eq_nil_of_length_eq_zero h
          subst a
          simp [lastLen] at h'
      | cons y ys =>
          cases a with
          | nil => simp at h
          | cons x xs =>
              exact Or.inr (Or.inr (Or.inl
                ⟨by simp only [List.length_cons] at h ⊢; omega, h'⟩))
    · cases b with
      | nil =>
          have ha : a = [] := List.eq_nil_of_length_eq_zero h
          subst a
          exact Or.inl rfl
      | cons y ys =>
          cases a with
          | nil => simp at h
          | cons x xs =>
              exact Or.inr (Or.inr (Or.inr ⟨by simp only [List.length_cons] at h ⊢; omega, h',
                List.lex_cons_iff.mpr h''⟩))

/-- Une suite construite par `pick` n'est jamais vide si son initialisation ne
l'est pas. -/
theorem foldl_pick_ne_nil (l : List Word) (g : Word → List Word) (init : List Word)
    (hinit : init ≠ []) (hg : ∀ v, g v ≠ []) :
    l.foldl (fun acc v => pick acc (g v)) init ≠ [] := by
  induction l generalizing init with
  | nil => exact hinit
  | cons v vs ih =>
      simp only [List.foldl_cons]
      refine ih _ ?_
      intro hnil
      rcases pick_is_left_or_right init (g v) with h | h <;> rw [h] at hnil
      · exact hinit hnil
      · exact hg v hnil

/-- `Ge` est antisymétrique : deux suites également dominantes sont égales.
C'est ce qui donne l'unicité du résultat départagé. -/
theorem ge_antisymm {a b : List Word} (hab : Ge a b) (hba : Ge b a) : a = b := by
  rcases better_trichotomy a b with h | h | h
  · rcases hba with h2 | h2
    · exact h2.symm
    · exact (better_asymm h h2).elim
  · exact h
  · rcases hab with h2 | h2
    · exact h2
    · exact (better_asymm h h2).elim

end Mots
