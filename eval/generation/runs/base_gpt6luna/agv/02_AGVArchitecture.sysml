package AGVArchitecture {
    private import ScalarValues::*;
    private import AGVDefinitions::*;
    private import AGVBehavior::*;

    part def Chassis {
        attribute mass_kg : Real = 80.0;
    }

    part def DriveModule {
        attribute mass_kg : Real = 16.0;
        port driveCommand : DriveCommandPort;
        perform action drive : DriveRoute;
    }

    part def Battery {
        attribute mass_kg : Real = 30.0;
        attribute capacity_kWh : Real = 2.4;
        attribute ratedVoltage_V : Real = 48.0;
        port chargingPower : BatteryChargingPort;
    }

    part def NavigationController {
        attribute mass_kg : Real = 5.0;
        port scanInput : ControllerScanPort;
        port driveOutput : ControllerDrivePort;
        perform action receiveCommand : ReceiveCommand;
        perform action planRoute : PlanRoute;
        perform action reportCompletion : ReportCompletion;
    }

    part def LiDAR {
        attribute mass_kg : Real = 4.0;
        port scanOutput : LiDARScanPort;
    }

    part def SafetyScanner {
        attribute mass_kg : Real = 3.0;
    }

    part def AGV {
        part chassis : Chassis;
        part leftDriveModule : DriveModule;
        part rightDriveModule : DriveModule;
        part battery : Battery;
        part navigationController : NavigationController;
        part lidar : LiDAR;
        part safetyScanner : SafetyScanner;

        attribute maxPayload_kg : Real = 100.0;
        attribute maxSpeed_m_per_s : Real = 1.8;
        attribute averagePower_kW : Real = 0.25;

        attribute totalMass_kg : Real =
            chassis.mass_kg
            + leftDriveModule.mass_kg
            + rightDriveModule.mass_kg
            + battery.mass_kg
            + navigationController.mass_kg
            + lidar.mass_kg
            + safetyScanner.mass_kg;

        attribute continuousOperation_h : Real =
            battery.capacity_kWh / averagePower_kW;

        port radio : AGVRadioPort;

        interface scanConnection : ScanInterface
            connect lidar.scanOutput to navigationController.scanInput;

        interface leftDriveConnection : DriveControlInterface
            connect navigationController.driveOutput to leftDriveModule.driveCommand;

        interface rightDriveConnection : DriveControlInterface
            connect navigationController.driveOutput to rightDriveModule.driveCommand;

        perform action executeTransportTask : TransportTaskExecution;
        perform action loadUnload : LoadUnload;
    }

    part def FleetControlServer {
        port radio : ServerRadioPort;
    }

    part def ChargingStation {
        port chargingPower : ChargingStationPort;
    }

    part def AGVSystem {
        part agv : AGV;
        part fleetControlServer : FleetControlServer;
        part chargingStation : ChargingStation;

        interface wirelessConnection : WirelessInterface
            connect fleetControlServer.radio to agv.radio;

        interface chargingConnection : ChargingInterface
            connect chargingStation.chargingPower to agv.battery.chargingPower;
    }
}
