package ParkingDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値の型 ----
    attribute def Dimensions {
        attribute length : LengthValue;   // mm
        attribute width : LengthValue;    // mm
        attribute height : LengthValue;   // mm
    }

    // ---- 信号・アイテム ----
    item def Vehicle {
        attribute mass : MassValue;       // kg
    }
    item def EntryRequest;
    item def ExitRequest {
        attribute slotId : Integer;
    }
    item def DetectionSignal {
        attribute personPresent : Boolean;
        attribute vehiclePresent : Boolean;
    }
    item def DriveCommand {
        attribute targetPosition : Real;
        attribute enable : Boolean;
    }
    item def StatusReport {
        attribute occupied : Integer;
        attribute full : Boolean;
    }
    item def AlarmSignal {
        attribute code : Integer;
        attribute message : String;
    }

    // ---- ポート定義 ----
    port def RequestPort {
        out item entryRequest : EntryRequest;
        out item exitRequest : ExitRequest;
    }
    port def DetectionPort {
        out item detection : DetectionSignal;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def StatusPort {
        out item status : StatusReport;
        out item alarm : AlarmSignal;
    }

    // ---- インタフェース定義 ----
    interface def RequestInterface {
        end source : RequestPort;
        end target : ~RequestPort;
    }
    interface def DetectionInterface {
        end source : DetectionPort;
        end target : ~DetectionPort;
    }
    interface def DriveInterface {
        end source : DrivePort;
        end target : ~DrivePort;
    }
    interface def StatusInterface {
        end source : StatusPort;
        end target : ~StatusPort;
    }

    // ---- 部品定義 ----
    part def LiftUnit {
        attribute liftSpeed : Real;       // m/min
        port drive : ~DrivePort;
    }
    part def TurntableUnit {
        port drive : ~DrivePort;
    }
    part def TraverseCart {
        port drive : ~DrivePort;
    }
    part def Pallet {
        attribute size : Dimensions;      // mm
    }
    part def EntryExitGate {
        attribute isOpen : Boolean = false;
    }
    part def VehicleSensor {
        port detect : DetectionPort;
    }
    part def ControlPanel {
        port request : ~RequestPort;
        port detect : ~DetectionPort;
        port liftDrive : DrivePort;
        port turnDrive : DrivePort;
        port traverseDrive : DrivePort;
        port office : StatusPort;
    }
    part def OperationPanel {
        port request : RequestPort;
    }

    // ---- 外部 ----
    part def User;
    part def ManagementOffice {
        port status : ~StatusPort;
    }

    part def ParkingTower {
        attribute capacity : Integer;             // 台
        attribute liftSpeed : Real;               // m/min
        attribute maxVehicleMass : MassValue;     // kg
        attribute avgIOTime : Real;               // s
    }
}
