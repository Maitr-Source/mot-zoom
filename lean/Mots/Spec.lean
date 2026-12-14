import Mots.Search

/-!
# Pont entre le modèle Lean et la spécification mathématique

Ce fichier ferme formellement trois écarts relevés par l'audit (phase 1) :

* **Domaine** (`SpecPath`, `pathFrom_iff_specPath`) : la spécification exige
  `|start| ≥ m` et `m ≤ |x|` pour **tous** les mots du chemin, y compris le
  départ. Sous cette hypothèse de domaine, `SpecPath` coïncide avec
  `PathFrom`. Sans elle, `PathFrom` est plus permissif (le chemin `[start]`
  court est admis par le modèle).
* **Alphabet** (`SigmaWord`) : si le départ et le dictionnaire ne contiennent
  que des lettres `a-z`, tous les mots d'un chemin admissible aussi ; et
  l'ordre lexicographique de Lean, restreint à `a-z`, est celui de la
  spécification (`sigma_lex_iff`, par les valeurs des `Char`).
* **Unicité** (`eq_best_of_dominates`) : une suite admissible qui domine
  toutes les autres est nécessairement celle que `best` calcule.
-/

namespace Mots

/-! ## Chemins au sens de la spécification -/

/-- Chemin admissible au sens de `docs/specification.md` §5.1 : départ en
tête, sans répétition, queue dans le dictionnaire, **tous** les mots de
longueur au moins `m`, transitions valides. -/
def SpecPath (D : Finset Word) (m : Nat) (start : Word) (q : List Word) : Prop :=
  q.head? = some start ∧ q.Nodup ∧ (∀ x ∈ q.tail, x ∈ D) ∧
    (∀ x ∈ q, m ≤ x.length) ∧ q.IsChain (Step D m)

/-- Sous l'hypothèse de domaine `m ≤ |start|`, les deux notions coïncident. -/
theorem pathFrom_iff_specPath {D : Finset Word} {m : Nat} {start : Word}
    {q : List Word} (hstart : m ≤ start.length) :
    PathFrom D m {start} start q ↔ SpecPath D m start q := by
  constructor
  · intro h
    obtain ⟨-, hhead, hnodup, htail, hchain⟩ := h
    obtain ⟨a, t, rfl⟩ := List.exists_cons_of_ne_nil
      (show q ≠ [] from by rintro rfl; simp at hhead)
    have ha : a = start := by simpa using hhead
    subst a
    have hr := PathFrom.toReach ⟨Finset.mem_singleton_self _, rfl, hnodup, htail, hchain⟩
    refine ⟨rfl, hnodup, ?_, ?_, hchain⟩
    · intro x hx
      have hxmem : x ∈ insert start D :=
        hr.mem x (List.mem_of_mem_tail hx)
      rcases Finset.mem_insert.mp hxmem with rfl | hxD
      · exact absurd hx (List.nodup_cons.mp hnodup).1
      · exact hxD
    · intro x hx
      rcases List.mem_cons.mp hx with rfl | hxt
      · exact hstart
      · exact hr.length_ge x hxt
  · intro h
    obtain ⟨hhead, hnodup, htailD, _, hchain⟩ := h
    obtain ⟨a, t, rfl⟩ := List.exists_cons_of_ne_nil
      (show q ≠ [] from by rintro rfl; simp at hhead)
    have ha : a = start := by simpa using hhead
    subst a
    refine ⟨Finset.mem_singleton_self _, rfl, hnodup, ?_, hchain⟩
    intro x hx
    simp only [List.tail_cons, Finset.mem_singleton]
    intro hxs
    exact (List.nodup_cons.mp hnodup).1 (hxs ▸ hx)

/-- L'optimalité de `best` au sens de la spécification, sous `m ≤ |start|`. -/
theorem optimal_spec (D : Finset Word) (m : Nat) (start : Word)
    (hstart : m ≤ start.length) :
    SpecPath D m start (best D m ((insert start D).card - 1) start {start}) ∧
    ∀ q, SpecPath D m start q →
      Ge (best D m ((insert start D).card - 1) start {start}) q := by
  refine ⟨(pathFrom_iff_specPath hstart).mp (optimal D m start).1, ?_⟩
  intro q hq
  exact (optimal D m start).2 q ((pathFrom_iff_specPath hstart).mpr hq)

/-- Variante stricte : si `start ∈ D`, tout chemin strictement admissible est
un `SpecPath`, donc l'optimum ordinaire est aussi l'optimum strict. -/
theorem optimal_strict (D : Finset Word) (m : Nat) (start : Word)
    (hstart : m ≤ start.length) (_hD : start ∈ D) {q : List Word}
    (hq : SpecPath D m start q) :
    Ge (best D m ((insert start D).card - 1) start {start}) q :=
  (optimal_spec D m start hstart).2 q hq

/-- Unicité : une suite admissible qui en domine toutes les autres est celle
que `best` calcule. -/
theorem eq_best_of_dominates {D : Finset Word} {m : Nat} {start : Word}
    {q : List Word} (hq : PathFrom D m {start} start q)
    (hdom : ∀ r, PathFrom D m {start} start r → Ge q r) :
    q = best D m ((insert start D).card - 1) start {start} :=
  ge_antisymm (hdom _ (optimal D m start).1) ((optimal D m start).2 q hq)

/-! ## Alphabet `a-z` -/

/-- Mot sur l'alphabet `Σ = {a, …, z}`. -/
def SigmaWord (w : Word) : Prop := ∀ c ∈ w, 'a' ≤ c ∧ c ≤ 'z'

theorem Reach.sigmaWord {D : Finset Word} {m : Nat} {vis : Finset Word}
    {w : Word} {q : List Word} (h : Reach D m vis w q)
    (hw : SigmaWord w) (hD : ∀ x ∈ D, SigmaWord x) :
    ∀ x ∈ q, SigmaWord x := by
  intro x hx
  rcases Finset.mem_insert.mp (h.mem x hx) with rfl | hxD
  · exact hw
  · exact hD x hxD

theorem sigmaWord_tail {c : Char} {ws : Word} (h : SigmaWord (c :: ws)) :
    SigmaWord ws :=
  fun c' hc => h c' (List.mem_cons_of_mem c hc)

/-- L'ordre des caractères est celui de leurs valeurs (points de code) :
sur `a-z`, c'est l'ordre alphabétique de la spécification. -/
theorem char_lt_iff_val {c d : Char} : (c < d) ↔ c.val < d.val := Iff.rfl

/-- L'ordre lexicographique des listes de caractères coïncide, sur `Σ*`, avec
l'ordre lexicographique spécifié (comparaison des suites de points de code). -/
theorem sigma_lex_iff {a b : Word} (ha : SigmaWord a) (hb : SigmaWord b) :
    (a < b) ↔ (a.map Char.val < b.map Char.val) := by
  induction a generalizing b with
  | nil =>
      cases b with
      | nil => simp
      | cons y ys => simp
  | cons x xs ih =>
      cases b with
      | nil => simp
      | cons y ys =>
          have hxs : SigmaWord xs := sigmaWord_tail ha
          have hys : SigmaWord ys := sigmaWord_tail hb
          simp only [List.map_cons]
          -- Fait clé : à têtes distinctes, `Lex` se réduit à la comparaison des têtes.
          have key : ∀ {α : Type} [LT α] {a b : α} {l₁ l₂ : List α}, a ≠ b →
              (List.Lex (· < ·) (a :: l₁) (b :: l₂) ↔ a < b) := by
            intro α _ a b l₁ l₂ hab
            constructor
            · intro h
              cases h with
              | rel hlt => exact hlt
              | cons _ => exact absurd rfl hab
            · intro h
              exact List.Lex.rel h
          have valinj : Function.Injective Char.val := by
            intro a b h
            cases a
            cases b
            subst h
            rfl
          by_cases hxy : x = y
          · subst hxy
            exact List.lex_cons_iff.trans ((ih hxs hys).trans List.lex_cons_iff.symm)
          · have keyN : List.Lex (· < ·) (x.val :: xs.map Char.val)
                (y.val :: ys.map Char.val) ↔ x.val < y.val :=
              key (fun h => hxy (valinj h))
            constructor
            · intro h
              exact keyN.mpr ((key hxy).mp h)
            · intro h
              exact (key hxy).mpr (keyN.mp h)

end Mots
