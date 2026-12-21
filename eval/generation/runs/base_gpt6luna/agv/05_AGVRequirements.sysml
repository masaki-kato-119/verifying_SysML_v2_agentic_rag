package AGVRequirements {
    private import ScalarValues::*;
    private import AGVArchitecture::*;

    requirement def TotalMassRequirement {
        attribute id : String;
        subject agv : AGV;
        require constraint massLimit {
            agv.totalMass_kg <= 250.0
        }
    }

    requirement def MaximumSpeedRequirement {
        attribute id : String;
        subject agv : AGV;
        require constraint speedLimit {
            agv.maxSpeed_m_per_s <= 2.0
        }
    }

    requirement def ContinuousOperationRequirement {
        attribute id : String;
        subject agv : AGV;
        require constraint operationTime {
            agv.continuousOperation_h >= 8.0
        }
    }

    part design : AGVSystem;

    requirement totalMassRequirement : TotalMassRequirement {
        attribute id = "REQ-001";
    }

    requirement maximumSpeedRequirement : MaximumSpeedRequirement {
        attribute id = "REQ-002";
    }

    requirement continuousOperationRequirement : ContinuousOperationRequirement {
        attribute id = "REQ-003";
    }

    satisfy totalMassRequirement by design.agv;
    satisfy maximumSpeedRequirement by design.agv;
    satisfy continuousOperationRequirement by design.agv;

    verification def VerifyTotalMass {
        subject agv : AGV;
        objective {
            agv.totalMass_kg <= 250.0
        }
    }

    verification totalMassVerification : VerifyTotalMass;

    verify totalMassRequirement by totalMassVerification;

    calc def TotalMassRollup {
        in bodyMass_kg : Real;
        in leftDriveMass_kg : Real;
        in rightDriveMass_kg : Real;
        in batteryMass_kg : Real;
        in controllerMass_kg : Real;
        in lidarMass_kg : Real;
        in safetyScannerMass_kg : Real;
        out totalMass_kg : Real;

        constraint massRollupEquation {
            totalMass_kg ==
                bodyMass_kg
                + leftDriveMass_kg
                + rightDriveMass_kg
                + batteryMass_kg
                + controllerMass_kg
                + lidarMass_kg
                + safetyScannerMass_kg
        }
    }
}
