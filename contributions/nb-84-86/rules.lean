import Std

namespace NB8486

structure Adoption where
  approvedSchedule : Bool
  municipalAdoption : Bool

def approvedForAdoption (x : Adoption) : Prop := x.approvedSchedule = true
def adopted (x : Adoption) : Prop := x.municipalAdoption = true


-- Section 3 repeals Regulation 73-71.
def repealedRegulation : String := "73-71"

def citation : String := "Residential Properties Maintenance and Occupancy Code Approval Regulation"
def enablingAct : String := "Municipalities Act"
def annexedCode : String := "Schedule A"
def approvalForMunicipalAdoption (x : Adoption) : Prop :=
  approvedForAdoption x

end NB8486
