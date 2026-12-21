package TramDoorDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値の型 ----
    attribute def DoorWidth :> LengthValue;
    attribute def OpenCloseTime :> DurationValue;
    attribute def PinchDetectionForce :> ForceValue;
    attribute def MotorVoltage :> Real;

    // ---- 信号（ポートで流れる項目） ----
    item def DoorPermission {
        attribute openAllowed : Boolean;
        attribute closeAllowed : Boolean;
    }
    item def DoorRequest {
        attribute openRequested : Boolean;
        attribute closeRequested : Boolean;
    }
    item def PinchSignal {
        attribute detected : Boolean;
        attribute force : ForceValue;
    }
    item def DriveCommand {
        attribute direction : Integer; // 1: 開, -1: 閉, 0: 停止
        attribute voltage : Real;
    }
    item def DoorClosedConfirmation {
        attribute closedAndLocked : Boolean;
    }
    item def SpeedSignal {
        attribute speedKmh : Real;
    }

    // ---- ポート定義 ----
    port def PermissionPort {
        out item permission : DoorPermission;
    }
    port def PermissionInPort {
        in item permission : DoorPermission;
    }
    port def RequestPort {
        out item request : DoorRequest;
    }
    port def RequestInPort {
        in item request : DoorRequest;
    }
    port def PinchPort {
        out item pinch : PinchSignal;
    }
    port def PinchInPort {
        in item pinch : PinchSignal;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def DriveInPort {
        in item command : DriveCommand;
    }
    port def ClosedConfirmPort {
        out item confirmation : DoorClosedConfirmation;
    }
    port def ClosedConfirmInPort {
        in item confirmation : DoorClosedConfirmation;
    }
    port def SpeedInPort {
        in item speed : SpeedSignal;
    }
    port def SpeedOutPort {
        out item speed : SpeedSignal;
    }

    // ---- インタフェース定義 ----
    interface def PermissionInterface {
        end supplier : PermissionPort;
        end consumer : PermissionInPort;
        flow of DoorPermission from supplier.permission to consumer.permission;
    }
    interface def RequestInterface {
        end supplier : RequestPort;
        end consumer : RequestInPort;
        flow of DoorRequest from supplier.request to consumer.request;
    }
    interface def PinchInterface {
        end supplier : PinchPort;
        end consumer : PinchInPort;
        flow of PinchSignal from supplier.pinch to consumer.pinch;
    }
    interface def DriveInterface {
        end supplier : DrivePort;
        end consumer : DriveInPort;
        flow of DriveCommand from supplier.command to consumer.command;
    }
    interface def ClosedConfirmInterface {
        end supplier : ClosedConfirmPort;
        end consumer : ClosedConfirmInPort;
        flow of DoorClosedConfirmation from supplier.confirmation to consumer.confirmation;
    }
    interface def SpeedInterface {
        end supplier : SpeedOutPort;
        end consumer : SpeedInPort;
        flow of SpeedSignal from supplier.speed to consumer.speed;
    }

    // ---- 部品定義 ----
    part def DoorController {
        port permissionIn : PermissionInPort;
        port requestIn : RequestInPort;
        port pinchIn : PinchInPort;
        port driveOut : DrivePort;
        port closedOut : ClosedConfirmPort;
        port speedIn : SpeedInPort;
    }
    part def DoorMotor {
        attribute motorVoltage : MotorVoltage;
        port driveIn : DriveInPort;
    }
    part def PinchSensor {
        attribute detectionForce : PinchDetectionForce;
        port pinchOut : PinchPort;
    }
    part def OpenCloseButton {
        port requestOut : RequestPort;
    }
    part def DoorStatusSwitch {
        attribute closedAndLocked : Boolean;
    }
    part def StepLight;
    part def AnnouncementDevice;

    part def Door {
        attribute doorWidth : DoorWidth;
        attribute openCloseTime : OpenCloseTime;
    }

    part def DoorSystem {
        attribute doorCount : Natural;
    }

    // 外部の関係者
    part def Driver {
        port permissionOut : PermissionPort;
    }
    part def Passenger;
    part def TractionControl {
        port closedIn : ClosedConfirmInPort;
        port speedOut : SpeedOutPort;
    }
}
