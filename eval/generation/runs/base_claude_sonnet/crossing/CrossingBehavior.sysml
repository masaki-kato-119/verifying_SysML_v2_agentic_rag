package CrossingBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import CrossingDefinitions::*;
    import CrossingStructure::*;

    // ---- 振る舞い: 踏切を閉じる ----
    action def DetectApproach {
        in item detection : DetectionSignal;
        out item approachEvent : ApproachDetected;
    }
    action def StartWarning {
        in item approachEvent : ApproachDetected;
        out item lampCommand : DriveCommand;
        out item soundCommand : DriveCommand;
    }
    action def LowerBarrier {
        in item lampCommand : DriveCommand;
        out item barrierCommand : DriveCommand;
        out item closedFlag : Boolean;
    }
    action def CheckObstacle {
        in item closedFlag : Boolean;
        in item obstacleSignal : DetectionSignal;
        out item crossingSafe : Boolean;
    }

    action def CloseCrossing {
        in item trainDetection : DetectionSignal;
        in item obstacleSignal : DetectionSignal;
        out item barrierCommand : DriveCommand;
        out item soundCommand : DriveCommand;
        out item crossingSafe : Boolean;

        action detectApproach : DetectApproach;
        action startWarning : StartWarning;
        action lowerBarrier : LowerBarrier;
        action checkObstacle : CheckObstacle;

        bind trainDetection = detectApproach.detection;
        bind obstacleSignal = checkObstacle.obstacleSignal;

        flow detectApproach.approachEvent to startWarning.approachEvent;
        flow startWarning.lampCommand to lowerBarrier.lampCommand;
        flow lowerBarrier.closedFlag to checkObstacle.closedFlag;

        bind startWarning.soundCommand = soundCommand;
        bind lowerBarrier.barrierCommand = barrierCommand;
        bind checkObstacle.crossingSafe = crossingSafe;

        first start;
        then merge begin;
        then detectApproach;
        then startWarning;
        then lowerBarrier;
        then checkObstacle;
        then done;
    }

    // 制御器へ割り当てる
    part controllerBehavior : Controller {
        perform action closeCrossing : CloseCrossing;
    }

    // ---- 状態: 踏切の状態機械 ----
    state def CrossingStates {
        entry action initial;
        then state open;

        state open;
        state warning;
        state closing;
        state opening;
        state fault;

        transition openToWarning
            first open
            accept ApproachDetected
            then warning;

        transition warningToClosing
            first warning
            then closing;

        transition closingToOpening
            first closing
            accept PassageDetected
            then opening;

        transition openingToOpen
            first opening
            accept BarrierUp
            then open;

        transition openFail
            first open
            accept DetectorFailure
            then fault;

        transition warningFail
            first warning
            accept DetectorFailure
            then fault;

        transition closingFail
            first closing
            accept DetectorFailure
            then fault;

        transition openingFail
            first opening
            accept DetectorFailure
            then fault;

        transition faultRepair
            first fault
            accept RepairDone
            then open;
    }
}
