package CrossingDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値の型 ----
    attribute def SoundLevelValue :> Real;     // dB
    attribute def ChargeCapacityValue :> Real; // Ah

    // ---- 信号・イベント ----
    item def DetectionSignal {
        attribute detected : Boolean;
        attribute distance : LengthValue;
    }
    item def DriveCommand {
        attribute activate : Boolean;
    }
    item def StatusNotice {
        attribute stateName : String;
        attribute healthy : Boolean;
    }
    item def ApproachDetected;
    item def PassageDetected;
    item def DetectorFailure;
    item def RepairDone;
    item def BarrierUp;

    // ---- ポート定義 ----
    port def DetectionPort {
        out item detection : DetectionSignal;
    }
    port def DetectionInPort {
        in item detection : DetectionSignal;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def DriveInPort {
        in item command : DriveCommand;
    }
    port def StatusPort {
        out item notice : StatusNotice;
    }
    port def StatusInPort {
        in item notice : StatusNotice;
    }

    // ---- インタフェース定義 ----
    interface def DetectionInterface {
        end source : DetectionPort;
        end target : DetectionInPort;
    }
    interface def DriveInterface {
        end source : DrivePort;
        end target : DriveInPort;
    }
    interface def StatusInterface {
        end source : StatusPort;
        end target : StatusInPort;
    }

    // ---- 部品定義 ----
    part def Controller {
        port approachIn : DetectionInPort;
        port passageIn : DetectionInPort;
        port obstacleIn : DetectionInPort;
        port barrierCmd : DrivePort;
        port lampCmd : DrivePort;
        port soundCmd : DrivePort;
        port statusOut : StatusPort;
    }

    part def TrainDetector {
        port detectionOut : DetectionPort;
        attribute detectionRange : LengthValue;
    }
    part def ApproachDetector :> TrainDetector;
    part def PassageDetector :> TrainDetector;

    part def Barrier {
        port cmdIn : DriveInPort;
        attribute armLength : LengthValue;
        attribute closeTime : DurationValue;
    }
    part def WarningLamp {
        port cmdIn : DriveInPort;
    }
    part def AlarmSounder {
        port cmdIn : DriveInPort;
        attribute volume : SoundLevelValue;
    }
    part def ObstacleDetector {
        port detectionOut : DetectionPort;
    }
    part def Battery {
        attribute capacity : ChargeCapacityValue;
    }

    // ---- 外部 ----
    part def Train {
        attribute maxSpeed : SpeedValue;
    }
    part def RoadUser;
    part def TrafficControlCenter {
        port statusIn : StatusInPort;
    }

    part def LevelCrossing {
        attribute warningToCloseTime : DurationValue;
    }
}
