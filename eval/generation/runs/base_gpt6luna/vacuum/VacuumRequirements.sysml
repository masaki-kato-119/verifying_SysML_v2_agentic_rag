package VacuumRequirements {
    private import ScalarValues::*;
    private import VacuumStructure::*;

    requirement def SuctionForceRequirement {
        subject vacuum : RobotVacuum;
        require constraint {
            vacuum.suctionForce_Pa >= 2000.0
        }
    }

    requirement def CleaningDurationRequirement {
        subject vacuum : RobotVacuum;
        require constraint {
            vacuum.batteryCapacity_mAh / vacuum.averageCurrent_mA * 60.0 >= 90.0
        }
    }

    requirement def StepDetectionRequirement {
        subject vacuum : RobotVacuum;
        require constraint {
            vacuum.stepSensor.detectionHeight_mm >= 50.0 and
            vacuum.stepSensor.stopOnDetection == true
        }
    }

    requirement <'REQ-001'> reqSuctionForce : SuctionForceRequirement;
    requirement <'REQ-002'> reqCleaningDuration : CleaningDurationRequirement;
    requirement <'REQ-003'> reqStepDetection : StepDetectionRequirement;

    verification def SuctionForceVerification {
        subject vacuum : RobotVacuum;
        require constraint {
            vacuum.suctionForce_Pa >= 2000.0
        }
    }

    verification <'VER-001'> verifySuctionForce : SuctionForceVerification;
}
