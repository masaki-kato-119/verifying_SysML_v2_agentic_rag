package DoorRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import DoorStructure::*;

    requirement def PinchForceRequirement {
        doc /* 挟み込みの検知力は上限以下とする。 */
        subject sensor : PinchSensor;
        attribute forceLimit : ForceValue;
        require constraint { sensor.detectionForce <= forceLimit }
    }
    requirement def CloseTimeRequirement {
        doc /* 閉扉時間は上限以下とする。 */
        subject doors : DoorSystem;
        attribute timeLimit : DurationValue;
        require constraint { doors.closeTime <= timeLimit }
    }
    requirement def NoOpenWhileRunningRequirement {
        doc /* 速度が上限を超える走行中は開扉しない。 */
        subject controller : DoorController;
        attribute speedLimit : SpeedValue;
        require constraint { controller.openInhibitSpeed <= speedLimit }
    }

    requirement <'R-001'> pinchForce : PinchForceRequirement {
        subject sensor : PinchSensor;
        attribute :>> forceLimit = 150 [N];
    }
    requirement <'R-002'> closeTimeLimit : CloseTimeRequirement {
        subject doors : DoorSystem;
        attribute :>> timeLimit = 4 [s];
    }
    requirement <'R-003'> noOpenWhileRunning : NoOpenWhileRunningRequirement {
        subject controller : DoorController;
        attribute :>> speedLimit = 3 ['km/h'];
    }

    satisfy pinchForce by tramContext.doorSystem.pinchSensor;
    satisfy closeTimeLimit by tramContext.doorSystem;
    satisfy noOpenWhileRunning by tramContext.doorSystem.controller;

    verification def PinchForceTest {
        subject sensor : PinchSensor;
        objective {
            verify pinchForce;
        }
        return verdict : VerdictKind = PassIf(sensor.detectionForce <= pinchForce.forceLimit);
    }
    verification pinchForceTest : PinchForceTest {
        subject sensor = tramContext.doorSystem.pinchSensor;
    }
}
