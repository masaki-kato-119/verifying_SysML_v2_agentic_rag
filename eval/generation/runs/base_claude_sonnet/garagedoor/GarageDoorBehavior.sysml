package GarageDoorBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import GarageDoorStructure::*;

    // 状態遷移のトリガーとなる信号
    item def OpenCommand;
    item def CloseCommand;
    item def ObstacleDetected;
    item def UpperLimitReached;
    item def LowerLimitReached;

    // シャッターの状態機械
    state def ShutterStates {
        entry action initial;
        then state closed;

        state closed;
        state opening;
        state open;
        state closing;

        transition closed_to_opening
            first closed
            accept OpenCommand
            then opening;

        transition opening_to_open
            first opening
            accept UpperLimitReached
            then open;

        transition open_to_closing
            first open
            accept CloseCommand
            then closing;

        transition closing_to_closed
            first closing
            accept LowerLimitReached
            then closed;

        // 下降中に障害物を検知したら上昇中へ戻る
        transition closing_to_opening
            first closing
            accept ObstacleDetected
            then opening;
    }

    // 要求
    requirement def ObstacleReversalRequirement {
        subject shutterDevice : ShutterDevice;
        attribute reversalTime : DurationValue;
        doc /* 障害物を検知したら 0.5 s 以内に反転する。 */

        // 制約による形式化
        require constraint reversalTimeLimit {
            reversalTime <= 0.5 [s]
        }
    }

    part shutterDevice : ShutterDevice;

    requirement <'REQ-001'> obstacleReversal : ObstacleReversalRequirement {
        subject shutterDevice = GarageDoorBehavior::shutterDevice;
    }

    // 充足
    satisfy obstacleReversal by shutterDevice;

    // 検証
    verification def ObstacleReversalVerification {
        subject shutterUnderTest : ShutterDevice;
        objective {
            verify obstacleReversal;
        }
    }

    verification obstacleReversalVerification : ObstacleReversalVerification;
}
