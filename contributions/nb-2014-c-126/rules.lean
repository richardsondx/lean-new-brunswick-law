import Std

namespace NB2014C126

structure PlumbingFacts where
  age : Nat
  trainingContract : Bool
  supervised : Bool
  supervisorCertificate : Bool
  supervisorLicenceUnderAct : Bool
  inspectorOnDuty : Bool
  negligent : Bool
  regulationBreach : Bool
  bylawBreach : Bool
  interference : Bool
  orderDisobeyed : Bool
  courtOrderDisobeyed : Bool
  ministerApproved : Bool
  healthConflict : Bool
  publicInterest : Bool

def apprentice (x : PlumbingFacts) : Prop :=
  16 ≤ x.age ∧ x.trainingContract = true ∧ x.supervised = true ∧
  x.supervisorCertificate = true ∧ x.supervisorLicenceUnderAct = true

def immunity (x : PlumbingFacts) : Prop := x.inspectorOnDuty = true ∧ x.negligent = false
def categoryB (x : PlumbingFacts) : Prop := x.regulationBreach = true ∨ x.bylawBreach = true
def categoryE (x : PlumbingFacts) : Prop := x.interference = true ∨ x.orderDisobeyed = true
def categoryH (x : PlumbingFacts) : Prop := x.courtOrderDisobeyed = true
def bylawEffective (x : PlumbingFacts) : Prop := x.ministerApproved = true
def approvalPermitted (x : PlumbingFacts) : Prop :=
  x.healthConflict = false ∧ x.publicInterest = true


-- Sections 1–5 and 8–11. Authority and compliance facts are supplied by the caller.
def qualifiedPlumber (certificate licence : Bool) : Prop :=
  certificate = true ∧ licence = true
def standardMet (provincialWork prescribedStandardMet : Bool) : Prop :=
  provincialWork = true → prescribedStandardMet = true
inductive DelegatedAct where
  | boilerPressureVessel | electricalInstallation | elevatorsLifts
  deriving DecidableEq

def additionalPowersMayBeGranted
    (appointed chief ministerSpecified underListedAct : Bool) : Prop :=
  appointed = true ∧ chief = false ∧ ministerSpecified = true ∧ underListedAct = true

def hasDelegatedPower (appointed chief specified underListedAct : Bool)
    (_source : DelegatedAct) : Prop :=
  additionalPowersMayBeGranted appointed chief specified underListedAct
def appointmentDocumentAdmissible (ministerSignedOrPurported : Bool) : Prop :=
  ministerSignedOrPurported = true
def appointmentDocumentProof (admitted contraryEvidence : Bool) : Prop :=
  admitted = true ∧ contraryEvidence = false
def inspectorAccess (reasonableTime compliancePurpose inProvince : Bool) : Prop :=
  reasonableTime = true ∧ compliancePurpose = true ∧ inProvince = true
def complianceOrderMayBeMade (disobeyedInspector convictedForFailure : Bool) : Prop :=
  disobeyedInspector = true ∧ convictedForFailure = true

inductive RegulationSubject where
  | installation | materials | facilities | maintenance | licences | fees
  | ownerDuties | existingBuildings | inspections | appeals | administration
  deriving DecidableEq
def localRegulationMayCover (withinSection8a alreadyRegulated : Bool) : Prop :=
  withinSection8a = true ∧ alreadyRegulated = false
def localBylawMayProvidePermits (localGovernment permitOrFee : Bool) : Prop :=
  localGovernment = true ∧ permitOrFee = true
def localBylawMayAppointInspectors (localGovernment localInspector : Bool) : Prop :=
  localGovernment = true ∧ localInspector = true
def approvalBarred (x : PlumbingFacts) : Prop :=
  x.healthConflict = true ∨ x.publicInterest = false
def localExclusionProhibited (definedPlumbingSystem : Bool) : Prop :=
  definedPlumbingSystem = true

end NB2014C126
