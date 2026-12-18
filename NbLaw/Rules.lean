namespace NbLaw.Rules

structure Source where
  instrument : String
  context : String
  sectionId : String
  evidenceHash : String

structure Rule (Facts : Type) where
  source : Source
  applies : Facts → Prop
  exception : Facts → Prop
  outcome : Facts → Prop

def Rule.holds {Facts : Type} (r : Rule Facts) (x : Facts) : Prop :=
  r.applies x ∧ ¬ r.exception x → r.outcome x

def pilot : Source := ⟨"179", "body", "1", "28a8c827e9c1e9c206a35da19423f95eafaa138b64c68d54a07fb6e36737398b"⟩
example : pilot.sectionId = "1" := rfl
end NbLaw.Rules
