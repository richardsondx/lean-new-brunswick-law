import «contributions».«nb-2014-c-126».logic

namespace NB2014C126

/-- Articles 6, 7 et 10. La négligence écarte l’immunité.
The offence categories and ministerial approval conditions are distinct. -/
def immunite (x : PlumbingFacts) : Prop :=
  x.negligent = false ∧ x.inspectorOnDuty = true
def categorieE (x : PlumbingFacts) : Prop :=
  x.orderDisobeyed = true ∨ x.interference = true
theorem article6_bilingual (x : PlumbingFacts) : immunity x ↔ immunite x := by
  constructor <;> intro h <;> exact ⟨h.2, h.1⟩
theorem article7_bilingual (x : PlumbingFacts) : categoryE x ↔ categorieE x := by
  constructor
  · intro h
    exact h.elim Or.inr Or.inl
  · intro h
    exact h.elim Or.inr Or.inl
theorem approval_bar (x : PlumbingFacts) (h : x.healthConflict = true) :
    ¬ approvalPermitted x := by simp [approvalPermitted, h]

def plombierQualifie (certificat licence : Bool) : Prop :=
  licence = true ∧ certificat = true
theorem qualification_bilingue (cert licence : Bool) :
    qualifiedPlumber cert licence ↔ plombierQualifie cert licence := by
  constructor <;> intro h <;> exact ⟨h.2, h.1⟩
def infractionB (x : PlumbingFacts) : Prop :=
  x.bylawBreach = true ∨ x.regulationBreach = true
theorem infractionB_bilingue (x : PlumbingFacts) : categoryB x ↔ infractionB x := by
  constructor <;> intro h <;> exact h.elim Or.inr Or.inl
def refusObligatoire (x : PlumbingFacts) : Prop :=
  x.publicInterest = false ∨ x.healthConflict = true
theorem refus_bilingue (x : PlumbingFacts) :
    refusObligatoire x → ¬ approvalPermitted x := by
  intro h e
  rcases h with h | h
  · simpa [approvalPermitted, h] using e.2
  · simpa [approvalPermitted, h] using e.1

theorem refus_obligatoire_bilingue (x : PlumbingFacts) :
    approvalBarred x ↔ refusObligatoire x := by
  constructor <;> intro h <;> exact h.elim Or.inr Or.inl
inductive ClasseInfraction where
  | classeB | classeE | classeH
def classeApplicable (x : PlumbingFacts) : ClasseInfraction → Prop
  | .classeB => x.bylawBreach = true ∨ x.regulationBreach = true
  | .classeE => x.orderDisobeyed = true ∨ x.interference = true
  | .classeH => x.courtOrderDisobeyed = true
theorem classeB_bilingue (x : PlumbingFacts) : categoryB x ↔ classeApplicable x .classeB := by
  exact infractionB_bilingue x
theorem classeE_bilingue (x : PlumbingFacts) : categoryE x ↔ classeApplicable x .classeE := by
  exact article7_bilingual x
theorem classeH_bilingue (x : PlumbingFacts) : categoryH x ↔ classeApplicable x .classeH := Iff.rfl

end NB2014C126
