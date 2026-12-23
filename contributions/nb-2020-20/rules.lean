import Std

namespace NB202020

structure Development where
  lotArea : Nat
  regulatedRoadBoundary : Bool
  setbackMetres : Nat
  newBuilding : Bool
  newSystemInstallation : Bool
  existingSystem : Bool
  changeUse : Bool
  extraBedroom : Bool
  expandFootprint : Bool
  repairOnly : Bool
  sewage : Bool
  wellfield : Bool
  watershed : Bool
  nearWater : Bool
  addressOrRequest : Bool
  setbackCertificate : Bool
  healthApproval : Bool
  healthAcknowledgement : Bool
  wellfieldExemption : Bool
  wellfieldAcknowledgement : Bool
  watershedExemption : Bool
  watershedAcknowledgement : Bool
  waterPermit : Bool
  waterWaiver : Bool
  waterAcknowledgement : Bool

def sewageRequired (x : Development) : Prop :=
  x.sewage = true ∧
    ((x.newBuilding = true ∧ x.newSystemInstallation = true) ∨ (x.existingSystem = true ∧
      (x.changeUse = true ∨ (x.lotArea < 4000 ∧
        (x.extraBedroom = true ∨ x.expandFootprint = true)))))

def waterEvidenceRequired (x : Development) : Prop :=
  x.nearWater = true ∧ ¬ (x.repairOnly = true ∧ x.expandFootprint = false)

def documents (x : Development) : Prop :=
  x.addressOrRequest = true ∧
  ((x.regulatedRoadBoundary = true ∧ x.setbackMetres < 30) → x.setbackCertificate = true) ∧
  (sewageRequired x → x.healthApproval = true ∨ x.healthAcknowledgement = true) ∧
  (x.wellfield = true → x.wellfieldExemption = true ∨ x.wellfieldAcknowledgement = true) ∧
  (x.watershed = true → x.watershedExemption = true ∨ x.watershedAcknowledgement = true) ∧
  (waterEvidenceRequired x →
    x.waterPermit = true ∨ x.waterWaiver = true ∨ x.waterAcknowledgement = true)


-- Section 2(1) requires compliance with each named enactment.
def officerCompliance (emergency911 setback publicHealth cleanWater : Bool) : Prop :=
  emergency911 = true ∧ setback = true ∧ publicHealth = true ∧ cleanWater = true
def acknowledgementDuty (applicantRequests ministerOfOpinion : Bool) : Prop :=
  applicantRequests = true ∧ ministerOfOpinion = true
-- The external enactments determine whether a minister may give an exemption.

end NB202020
