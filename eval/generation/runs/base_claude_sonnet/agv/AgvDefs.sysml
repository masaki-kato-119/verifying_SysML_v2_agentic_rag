package AgvDefs {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 授受される品目 ----
    item def Command {
        attribute destination : String;
        attribute payloadId : String;
    }
    item def StatusReport {
        attribute stateName : String;
        attribute batteryRatio : Real;
    }
    item def ScanData {
        attribute pointCount : Integer;
    }
    item def SpeedCommand {
        attribute targetSpeed : SpeedValue;
    }
    item def PowerFlow {
        attribute power : PowerValue;
    }
    item def Route {
        attribute waypointCount : Integer;
    }

    // ---- 状態遷移のトリガ ----
    item def TaskAssigned;
    item def ArrivedAtStation;
    item def LoadingDone;
    item def ObstacleDetected;
    item def BatteryLow;
    item def ChargeComplete;
    item def EmergencyCleared;

    // ---- ポート定義 ----
    port def WirelessLinkPort {
        out item report : StatusReport;
        in item command : Command;
    }
    port def ChargePort {
        out item supply : PowerFlow;
    }
    port def ScanPort {
        out item scan : ScanData;
    }
    port def SpeedCmdPort {
        out item speedCmd : SpeedCommand;
    }

    // ---- インタフェース定義 ----
    interface def WirelessLink {
        end server : WirelessLinkPort;
        end vehicle : ~WirelessLinkPort;
    }
    interface def ChargeLink {
        end station : ChargePort;
        end battery : ~ChargePort;
    }
    interface def ScanLink {
        end lidarEnd : ScanPort;
        end controllerEnd : ~ScanPort;
    }
    interface def SpeedLink {
        end controllerEnd : SpeedCmdPort;
        end driveEnd : ~SpeedCmdPort;
    }

    // ---- 部品定義 ----
    part def Body {
        attribute mass : MassValue;
    }
    part def DriveModule {
        attribute mass : MassValue;
        port speedIn : ~SpeedCmdPort;
    }
    part def Battery {
        attribute mass : MassValue;
        attribute capacity : EnergyValue;
        attribute ratedVoltage : ElectricPotentialDifferenceValue;
        port chargeIn : ~ChargePort;
    }
    part def NavigationController {
        attribute mass : MassValue;
        port scanIn : ~ScanPort;
        port speedOut : SpeedCmdPort;
        port link : ~WirelessLinkPort;
    }
    part def Lidar {
        attribute mass : MassValue;
        port scanOut : ScanPort;
    }
    part def SafetyScanner {
        attribute mass : MassValue;
    }
    part def ControlServer {
        port link : WirelessLinkPort;
    }
    part def ChargingStation {
        port chargeOut : ChargePort;
    }
}
