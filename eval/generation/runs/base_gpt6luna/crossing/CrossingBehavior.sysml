package CrossingBehavior {
    public import ScalarValues::*;
    public import CrossingDefinitions::*;

    action def DetectApproach {
        in item approachSignal : DetectionSignal;
        out item approachDetected : Boolean;
    }

    action def StartWarning {
        in item activation : Boolean;
        out item warningStarted : Boolean;
    }

    action def LowerBarrier {
        in item activation : Boolean;
        out item barrierLowered : Boolean;
    }

    action def CheckObstruction {
        in item activation : Boolean;
        in item obstacleSignal : DetectionSignal;
        out item crossingClear : Boolean;
    }

    action def CloseCrossing {
        in item approachSignal : DetectionSignal;
        in item obstacleSignal : DetectionSignal;
        out item crossingClear : Boolean;

        action detectApproach : DetectApproach;
        action startWarning : StartWarning;
        action lowerBarrier : LowerBarrier;
        action checkObstruction : CheckObstruction;

        flow approachSignal to detectApproach.approachSignal;
        flow detectApproach.approachDetected to startWarning.activation;
        flow startWarning.warningStarted to lowerBarrier.activation;
        flow lowerBarrier.barrierLowered to checkObstruction.activation;
        flow obstacleSignal to checkObstruction.obstacleSignal;
        flow checkObstruction.crossingClear to crossingClear;
    }

    event def ApproachDetected;
    event def TrainPassed;
    event def DetectorFailure;

    state def CrossingStateMachine {
        state Open;
        state Warning;
        state Blocked;
        state Raising;
        state Fault;

        transition beginWarning
            first Open
            accept ApproachDetected
            then Warning;

        transition finishClosing
            first Warning
            accept TrainPassed
            then Blocked;

        transition beginOpening
            first Blocked
            accept TrainPassed
            then Raising;

        transition finishOpening
            first Raising
            accept TrainPassed
            then Open;

        transition openFault
            first Open
            accept DetectorFailure
            then Fault;

        transition warningFault
            first Warning
            accept DetectorFailure
            then Fault;

        transition blockedFault
            first Blocked
            accept DetectorFailure
            then Fault;

        transition raisingFault
            first Raising
            accept DetectorFailure
            then Fault;
    }
}
