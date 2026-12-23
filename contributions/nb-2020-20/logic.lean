import «contributions».«nb-2020-20».rules

namespace NB202020

def sewageCheck (x : Development) : Bool :=
  x.sewage && ((x.newBuilding && x.newSystemInstallation) || (x.existingSystem &&
    (x.changeUse || (decide (x.lotArea < 4000) && (x.extraBedroom || x.expandFootprint)))))
theorem sewageCheck_correct (x : Development) :
    sewageCheck x = true ↔ sewageRequired x := by
  simp [sewageCheck, sewageRequired, Bool.and_eq_true, Bool.or_eq_true]
theorem setback_boundary (x : Development) (h : x.setbackMetres = 30)
    : ¬ x.setbackMetres < 30 := by omega
theorem repair_exemption (x : Development) (h : x.repairOnly = true)
    (e : x.expandFootprint = false) : ¬ waterEvidenceRequired x := by
  intro w
  exact w.2 ⟨h, e⟩

end NB202020
