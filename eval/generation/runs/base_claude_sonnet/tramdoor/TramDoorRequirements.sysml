package TramDoorRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import TramDoorDefinitions::*;
    import TramDoorSystem::*;
    import TramDoorBehavior::*;

    requirement def PinchForceRequirement {
        doc /* 挟み込みの検知力は 150 N 以下とする。 */
        attribute detectionForce : ForceValue;
        attribute maxForce : ForceValue = 150 [N];
        require constraint { detectionForce <= maxForce }
    }

    requirement def CloseTimeRequirement {
        doc /* 閉扉時間は 4 s 以下とする。 */
        attribute closeTime : DurationValue;
        attribute maxTime : DurationValue = 4 [s];
        require constraint { closeTime <= maxTime }
    }

    requirement def NoOpenWhileRunningRequirement {
        doc /* 走行中（速度 > 3 km/h）は開扉しない。 */
        attribute speedKmh : Real;
        attribute openCommanded : Boolean;
        attribute thresholdKmh : Real = 3.0;
        require constraint { speedKmh > thresholdKmh implies not openCommanded }
    }

    requirement pinchForce : PinchForceRequirement {
        doc /* REQ-DOOR-001 */
        attribute :>> detectionForce = tramDoorContext.doorSystem.pinchSensor.detectionForce;
    }

    requirement closeTime : CloseTimeRequirement {
        doc /* REQ-DOOR-002 */
        attribute :>> closeTime = tramDoorContext.doorSystem.door::openCloseTime;
    }

    requirement noOpenWhileRunning : NoOpenWhileRunningRequirement {
        doc /* REQ-DOOR-003 */
    }

    // 充足の関係
    satisfy pinchForce by tramDoorContext.doorSystem.pinchSensor;
    satisfy closeTime by tramDoorContext.doorSystem.door;
    satisfy noOpenWhileRunning by tramDoorStateContext.doorController;

    // 検証
    verification def PinchForceTest {
        doc /* 挟み込み検知力の試験。 */
        subject testTarget : PinchSensor;
        objective {
            verify pinchForce;
        }
    }

    part pinchForceTestRun {
        perform action verifyPinch;
    }
}
