package CrossingStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import CrossingDefinitions::*;

    part crossingSystem : LevelCrossing {
        attribute :>> warningToCloseTime = 20 [s];

        part controller : Controller;
        part approachDetector : ApproachDetector {
            attribute :>> detectionRange = 800 [m];
        }
        part passageDetector : PassageDetector {
            attribute :>> detectionRange = 50 [m];
        }
        part barrier : Barrier {
            attribute :>> armLength = 5 [m];
            attribute :>> closeTime = 8 [s];
        }
        part warningLamp : WarningLamp;
        part alarmSounder : AlarmSounder {
            attribute :>> volume = 85;
        }
        part obstacleDetector : ObstacleDetector;
        part battery : Battery {
            attribute :>> capacity = 100;
        }

        // 検知信号
        interface approachToController : DetectionInterface connect
            source ::> approachDetector.detectionOut to target ::> controller.approachIn;
        interface passageToController : DetectionInterface connect
            source ::> passageDetector.detectionOut to target ::> controller.passageIn;
        interface obstacleToController : DetectionInterface connect
            source ::> obstacleDetector.detectionOut to target ::> controller.obstacleIn;

        // 駆動指令
        interface controllerToBarrier : DriveInterface connect
            source ::> controller.barrierCmd to target ::> barrier.cmdIn;
        interface controllerToLamp : DriveInterface connect
            source ::> controller.lampCmd to target ::> warningLamp.cmdIn;
        interface controllerToSounder : DriveInterface connect
            source ::> controller.soundCmd to target ::> alarmSounder.cmdIn;
    }

    // 外部要素
    part train : Train {
        attribute :>> maxSpeed = 33 [m/s];
    }
    part roadUser : RoadUser;
    part controlCenter : TrafficControlCenter;

    // 状態通知は踏切の外側（運行管理センター）へ
    interface statusToCenter : StatusInterface connect
        source ::> crossingSystem.controller.statusOut to target ::> controlCenter.statusIn;
}
