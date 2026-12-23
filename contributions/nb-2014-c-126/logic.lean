import «contributions».«nb-2014-c-126».rules

namespace NB2014C126

def apprenticeCheck (x : PlumbingFacts) : Bool :=
  decide (16 ≤ x.age) && x.trainingContract && x.supervised && x.supervisorCertificate && x.supervisorLicenceUnderAct
theorem apprenticeCheck_correct (x : PlumbingFacts) :
    apprenticeCheck x = true ↔ apprentice x := by
  simp [apprenticeCheck, apprentice, Bool.and_eq_true, and_assoc]
theorem negligence_excludes_immunity (x : PlumbingFacts) (h : x.negligent = true) :
    ¬ immunity x := by
  intro e
  have := e.2
  simp [h] at this
theorem approval_requires_public_interest (x : PlumbingFacts)
    (h : x.publicInterest = false) : ¬ approvalPermitted x := by
  intro e
  simp [approvalPermitted, h] at e

theorem categoryB_correct (x : PlumbingFacts) :
    categoryB x ↔ (x.regulationBreach = true ∨ x.bylawBreach = true) := Iff.rfl
theorem categoryH_correct (x : PlumbingFacts) :
    categoryH x ↔ x.courtOrderDisobeyed = true := Iff.rfl
theorem no_unspecified_delegation (a c l : Bool) (act : DelegatedAct) :
    ¬ hasDelegatedPower a c false l act := by
  simp [hasDelegatedPower, additionalPowersMayBeGranted]

theorem delegation_requires_specification (a c l : Bool) (act : DelegatedAct) :
    ¬ hasDelegatedPower a c false l act := no_unspecified_delegation a c l act
theorem mandatory_refusal (x : PlumbingFacts) : approvalBarred x → ¬ approvalPermitted x := by
  intro h e
  rcases h with h | h
  · simpa [h] using e.1
  · simpa [h] using e.2

end NB2014C126
