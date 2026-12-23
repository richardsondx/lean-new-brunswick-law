import «contributions».«nb-84-86».rules

namespace NB8486

def adoptionCheck (x : Adoption) : Bool := x.approvedSchedule && x.municipalAdoption
theorem adoptionCheck_correct (x : Adoption) :
    adoptionCheck x = true ↔ approvedForAdoption x ∧ adopted x := by
  simp [adoptionCheck, approvedForAdoption, adopted, Bool.and_eq_true]
theorem approval_does_not_imply_adoption :
    ∃ x : Adoption, approvedForAdoption x ∧ ¬ adopted x := by
  exact ⟨⟨true, false⟩, rfl, by intro h; cases h⟩

end NB8486
