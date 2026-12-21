package ShutterBehaviorAndRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import ShutterStructure::*;

    state def ShutterStateMachine {
        attribute openCommand : Boolean;
        attribute closeCommand : Boolean;
        attribute obstacleDetected : Boolean;
        attribute upperLimitReached : Boolean;
        attribute lowerLimitReached : Boolean;

        state closed;
        state raising;
        state open;
        state lowering;

        transition beginOpening
            first closed
            then raising
            if openCommand;

        transition reachOpenLimit
            first raising
            then open
            if upperLimitReached;

        transition beginClosing
            first open
            then lowering
            if closeCommand;

        transition obstacleReversal
            first lowering
            then raising
            if obstacleDetected;

        transition reachClosedLimit
            first lowering
            then closed
            if lowerLimitReached;
    }

    requirement def ObstacleReversalRequirement {
        attribute id : String = "REQ-001";
        subject system : ShutterSystem;

        require constraint reversalWithinLimit {
            system.controller.obstacleReversalTime <= 0.5 [s];
        }
    }

    verification def ObstacleReversalVerification {
        subject systemUnderTest : ShutterSystem;

        objective {
            systemUnderTest.controller.obstacleReversalTime <= 0.5 [s];
        }
    }

    part def ShutterSystemBehaviorAndVerification {
        part system : ShutterSystem;
        state machine shutterStates : ShutterStateMachine;

        requirement obstacleReversal : ObstacleReversalRequirement;
        verification obstacleReversalVerification : ObstacleReversalVerification;

        satisfy obstacleReversal by system;
        verify obstacleReversal by obstacleReversalVerification;
    }
}
