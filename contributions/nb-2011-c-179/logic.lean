import «contributions».«nb-2011-c-179».rules

namespace NB2011C179

def recognizesWill (w : WillFacts) : Bool :=
  w.isWill && w.compliesWithAnnex (annexTo convention)

theorem recognizesWill_correct (w : WillFacts) :
    recognizesWill w = true ↔ internationalWill w := by
  simp [recognizesWill, internationalWill, Bool.and_eq_true]

theorem requiresWill (w : WillFacts) (h : w.isWill = false) :
    recognizesWill w = false := by simp [recognizesWill, h]

example : recognizesWill ⟨true, fun _ => true⟩ = true := rfl
example : recognizesWill ⟨true, fun _ => false⟩ = false := rfl

end NB2011C179
