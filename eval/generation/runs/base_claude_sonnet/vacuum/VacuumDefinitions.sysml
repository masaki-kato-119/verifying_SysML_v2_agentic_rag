package VacuumDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- value types ----
    attribute def SuctionValue :> ScalarValues::Real;
    attribute def CapacityMah :> ScalarValues::Real;
    attribute def VolumeLiter :> ScalarValues::Real;

    // ---- items flowing through ports ----
    item def MeasurementData {
        attribute distance : ScalarValues::Real;
        attribute heightDelta : ScalarValues::Real;
    }
    item def DriveCommand {
        attribute targetSpeed : ScalarValues::Real;
        attribute turnRate : ScalarValues::Real;
    }
    item def FanCommand {
        attribute power : ScalarValues::Real;
    }
    item def PowerFlow {
        attribute current : ScalarValues::Real;
    }
    item def AppCommand {
        attribute command : ScalarValues::String;
    }
    item def StatusNotice {
        attribute status : ScalarValues::String;
    }
    item def RoomMap;
    item def RoutePlan;
    item def CleaningRequest;
    item def CleaningReport;

    // ---- signals / events ----
    item def LowBatteryEvent;
    item def DockReachedEvent;
    item def BrushJamEvent;
    item def ResolvedEvent;
    item def StartEvent;
    item def FullChargeEvent;

    // ---- ports ----
    port def MeasurementOutPort {
        out item measurement : MeasurementData;
    }
    port def DriveCommandOutPort {
        out item drive : DriveCommand;
    }
    port def FanCommandOutPort {
        out item fan : FanCommand;
    }
    port def PowerOutPort {
        out item power : PowerFlow;
    }
    port def AppLinkPort {
        out item notice : StatusNotice;
        in item request : AppCommand;
    }

    // ---- interfaces ----
    interface def MeasurementInterface {
        end source : MeasurementOutPort;
        end sink : ~MeasurementOutPort;
    }
    interface def DriveInterface {
        end source : DriveCommandOutPort;
        end sink : ~DriveCommandOutPort;
    }
    interface def FanInterface {
        end source : FanCommandOutPort;
        end sink : ~FanCommandOutPort;
    }
    interface def PowerSupplyInterface {
        end source : PowerOutPort;
        end sink : ~PowerOutPort;
    }
    interface def AppInterface {
        end vacuumSide : AppLinkPort;
        end appSide : ~AppLinkPort;
    }

    // ---- part definitions ----
    part def DriveWheelModule {
        attribute mass : MassValue;
        attribute maxSpeed : SpeedValue;
        port driveIn : ~DriveCommandOutPort;
    }
    part def SuctionFan {
        attribute mass : MassValue;
        attribute suction : PressureValue;
        port fanIn : ~FanCommandOutPort;
    }
    part def MainBrush {
        attribute mass : MassValue;
    }
    part def DustBox {
        attribute mass : MassValue;
        attribute capacity : VolumeLiter;
    }
    part def Battery {
        attribute mass : MassValue;
        attribute capacityMah : CapacityMah;
        port chargeIn : ~PowerOutPort;
    }
    part def LidarSensor {
        attribute mass : MassValue;
        port measureOut : MeasurementOutPort;
    }
    part def CliffSensor {
        attribute mass : MassValue;
        port measureOut : MeasurementOutPort;
    }
    part def ControlBoard {
        attribute mass : MassValue;
        port lidarIn : ~MeasurementOutPort;
        port cliffIn : ~MeasurementOutPort;
        port driveOut : DriveCommandOutPort;
        port fanOut : FanCommandOutPort;
        port appPort : AppLinkPort;
    }
    part def VacuumBody {
        attribute mass : MassValue;
    }
    part def User;
    part def ChargingDock {
        port powerOut : PowerOutPort;
    }
    part def SmartphoneApp {
        port appPort : ~AppLinkPort;
    }
    part def RobotVacuum {
        attribute totalMass : MassValue;
        attribute suctionPower : PressureValue;
        attribute batteryCapacityMah : CapacityMah;
        attribute travelSpeed : SpeedValue;
        attribute dustBoxCapacity : VolumeLiter;
    }
}
