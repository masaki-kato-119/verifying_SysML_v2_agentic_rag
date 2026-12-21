package AGVDefinitions {
    private import ScalarValues::*;

    item def TransportOrder;
    item def RoutePlan;
    item def DriveCommand;
    item def CompletionReport;
    item def ScanData;
    item def WirelessCommand;
    item def StatusReport;
    item def ChargingPower;

    port def ServerRadioPort {
        out item command : WirelessCommand;
        in item status : StatusReport;
    }

    port def AGVRadioPort {
        in item command : WirelessCommand;
        out item status : StatusReport;
    }

    port def ChargingStationPort {
        out item power : ChargingPower;
    }

    port def BatteryChargingPort {
        in item power : ChargingPower;
    }

    port def LiDARScanPort {
        out item scan : ScanData;
    }

    port def ControllerScanPort {
        in item scan : ScanData;
    }

    port def ControllerDrivePort {
        out item speedCommand : DriveCommand;
    }

    port def DriveCommandPort {
        in item speedCommand : DriveCommand;
    }

    interface def WirelessInterface {
        end server : ServerRadioPort;
        end agv : AGVRadioPort;
    }

    interface def ChargingInterface {
        end station : ChargingStationPort;
        end battery : BatteryChargingPort;
    }

    interface def ScanInterface {
        end lidar : LiDARScanPort;
        end controller : ControllerScanPort;
    }

    interface def DriveControlInterface {
        end controller : ControllerDrivePort;
        end driveModule : DriveCommandPort;
    }

    action def ReceiveCommand {
        in item commandIn : WirelessCommand;
        out item orderOut : TransportOrder;
    }

    action def PlanRoute {
        in item orderIn : TransportOrder;
        out item routeOut : RoutePlan;
    }

    action def DriveRoute {
        in item routeIn : RoutePlan;
        out item arrivalOut : RoutePlan;
    }

    action def LoadUnload {
        in item arrivalIn : RoutePlan;
        out item deliveryOut : TransportOrder;
    }

    action def ReportCompletion {
        in item deliveryIn : TransportOrder;
        out item reportOut : CompletionReport;
    }
}
