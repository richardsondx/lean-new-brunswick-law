import «contributions».«nb-84-86».logic

namespace NB8486

/-- Article 2. Approbation du code pour adoption par les municipalités.
Approval for adoption does not itself establish municipal adoption. -/
def approuvePourAdoption (x : Adoption) : Prop := x.approvedSchedule = true
theorem article2_bilingual (x : Adoption) :
    approvedForAdoption x ↔ approuvePourAdoption x := Iff.rfl
theorem article2_no_automatic_adoption :
    ∃ x : Adoption, approuvePourAdoption x ∧ ¬ adopted x :=
  approval_does_not_imply_adoption

theorem approbation_pour_adoption (x : Adoption) :
    approvalForMunicipalAdoption x ↔ approuvePourAdoption x := Iff.rfl

end NB8486
