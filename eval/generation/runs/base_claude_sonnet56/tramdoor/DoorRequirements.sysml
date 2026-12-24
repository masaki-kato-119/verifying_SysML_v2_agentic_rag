package DoorRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import DoorStructure::*;
    private import DoorConfiguration::*;

    requirement def <'REQ-DOOR-001'> PinchForceRequirement {
        doc /* 挟み込みの検知力は 150 N 以下とする。 */
        subject door : DoorSystem;
        require constraint { door.pinchSensor.pinchDetectionForce <= 150 [N] }
    }
    requirement def <'REQ-DOOR-002'> ClosingTimeRequirement {
        doc /* 閉扉時間は 4 s 以下とする。 */
        subject door : DoorSystem;
        require constraint { door.closingTime <= 4 [s] }
    }
    requirement def <'REQ-DOOR-003'> NoOpeningWhileRunningRequirement {
        doc /* 走行中（速度が 3 km/h を超える）は開扉しない。 */
        subject door : DoorSystem;
        require constraint {
            (door.vehicleSpeed > 3 ['km/h']) implies (not door.openingCommanded)
        }
    }

    requirement pinchForce : PinchForceRequirement;
    requirement closingTimeLimit : ClosingTimeRequirement;
    requirement noOpeningWhileRunning : NoOpeningWhileRunningRequirement;

    satisfy pinchForce by tram.doorSystem;
    satisfy closingTimeLimit by tram.doorSystem;
    satisfy noOpeningWhileRunning by tram.doorSystem;

    verification def PinchForceTest {
        subject door : DoorSystem;
        objective {
            verify pinchForce;
        }
        action measureForce {
            out attribute measuredForce : ForceValue = door.pinchSensor.pinchDetectionForce;
        }
        return verdict : VerdictKind = PassIf(measureForce.measuredForce <= 150 [N]);
    }

    verification pinchForceTest : PinchForceTest {
        subject door = tram.doorSystem;
    }
}
