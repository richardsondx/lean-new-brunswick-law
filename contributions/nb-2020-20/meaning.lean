import «contributions».«nb-2020-20».logic

namespace NB202020

/-- Articles 2–3. Documents de santé et exception pour les réparations.
The 4,000 m² threshold applies to existing sewage systems. -/
def preuveEauxUsees (x : Development) : Prop :=
  x.sewage = true ∧ ((x.newBuilding = true ∧ x.newSystemInstallation = true) ∨
    (x.existingSystem = true ∧ (x.changeUse = true ∨
      (x.extraBedroom = true ∧ x.lotArea < 4000) ∨
      (x.expandFootprint = true ∧ x.lotArea < 4000))))
theorem article3_bilingual (x : Development) :
    sewageRequired x ↔ preuveEauxUsees x := by
  unfold sewageRequired preuveEauxUsees
  constructor
  · intro h
    refine ⟨h.1, ?_⟩
    rcases h.2 with hn | ⟨he, hc | ⟨ha, hb | hf⟩⟩
    · exact Or.inl hn
    · exact Or.inr ⟨he, Or.inl hc⟩
    · exact Or.inr ⟨he, Or.inr (Or.inl ⟨hb, ha⟩)⟩
    · exact Or.inr ⟨he, Or.inr (Or.inr ⟨hf, ha⟩)⟩
  · intro h
    refine ⟨h.1, ?_⟩
    rcases h.2 with hn | ⟨he, hc | ⟨hb, ha⟩ | ⟨hf, ha⟩⟩
    · exact Or.inl hn
    · exact Or.inr ⟨he, Or.inl hc⟩
    · exact Or.inr ⟨he, Or.inr ⟨ha, Or.inl hb⟩⟩
    · exact Or.inr ⟨he, Or.inr ⟨ha, Or.inr hf⟩⟩
example (x : Development) (h : x.lotArea = 4000)
    (hc : x.changeUse = false) (hn : x.newBuilding = false) :
    ¬ sewageRequired x := by
  simp [sewageRequired, h, hc, hn]

end NB202020
