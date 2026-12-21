package ElevatorDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値・メッセージ ----
    item def CallRequest {
        attribute floor : Integer;
    }
    item def SpeedCommand {
        attribute targetSpeed : SpeedValue;
    }
    item def DoorCommand {
        attribute open : Boolean;
    }
    item def StatusReport {
        attribute floor : Integer;
        attribute healthy : Boolean;
    }
    item def OverSpeedSignal;
    item def ArrivalSignal;

    // ---- ポート定義 ----
    port def CallPort {
        out item call : CallRequest;
    }
    port def SpeedCommandPort {
        out item command : SpeedCommand;
    }
    port def DoorCommandPort {
        out item command : DoorCommand;
    }
    port def StatusPort {
        out item report : StatusReport;
        in item request : StatusReport;
    }

    // ---- インタフェース定義 ----
    interface def CallInterface {
        end source : CallPort;
        end target : ~CallPort;
    }
    interface def SpeedCommandInterface {
        end source : SpeedCommandPort;
        end target : ~SpeedCommandPort;
    }
    interface def DoorCommandInterface {
        end source : DoorCommandPort;
        end target : ~DoorCommandPort;
    }
    interface def StatusInterface {
        end controller : StatusPort;
        end center : ~StatusPort;
    }

    // ---- 部品定義 ----
    part def Car {
        attribute capacity : Integer;
        attribute loadLimit : MassValue;
    }
    part def Hoist {
        attribute motorPower : PowerValue;
        attribute ratedSpeed : SpeedValue;
        port speedIn : ~SpeedCommandPort;
    }
    part def ControlPanel {
        port callIn : ~CallPort[2];
        port speedOut : SpeedCommandPort;
        port doorOut : DoorCommandPort;
        port statusPort : StatusPort;
    }
    part def DoorUnit {
        port doorIn : ~DoorCommandPort;
    }
    part def CarOperatingPanel {
        port callOut : CallPort;
    }
    part def HallCallButton {
        attribute floor : Integer;
        port callOut : CallPort;
    }
    part def SafetyGear;
    part def User;
    part def MonitoringCenter {
        port statusPort : ~StatusPort;
    }
    part def ElevatorSystem {
        attribute floorCount : Integer;
    }
    part def Building {
        attribute floorCount : Integer;
    }
}
