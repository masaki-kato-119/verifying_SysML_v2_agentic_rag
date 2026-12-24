package AgvDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def TransportCommand;
    item def StatusReport;
    item def CompletionReport :> StatusReport;
    item def ElectricPower;
    item def ScanData;
    item def VelocityCommand;
    item def ObstacleDetected;
    item def Route;
    item def ArrivalNotice;
    item def TransferResult;
    item def ChargeComplete;
    item def ResetSignal;

    port def RadioPort {
        out item command : TransportCommand;
        in item report : StatusReport;
    }
    port def ChargePort {
        out item power : ElectricPower;
    }
    port def ScanPort {
        out item scan : ScanData;
    }
    port def VelocityPort {
        out item velocity : VelocityCommand;
    }
    port def SafetyPort {
        out item obstacle : ObstacleDetected;
    }

    interface def RadioInterface {
        end server : RadioPort;
        end vehicle : ~RadioPort;
        flow server.command to vehicle.command;
        flow vehicle.report to server.report;
    }
    interface def ChargeInterface {
        end source : ChargePort;
        end sink : ~ChargePort;
        flow source.power to sink.power;
    }
    interface def ScanInterface {
        end source : ScanPort;
        end sink : ~ScanPort;
        flow source.scan to sink.scan;
    }
    interface def VelocityInterface {
        end source : VelocityPort;
        end sink : ~VelocityPort;
        flow source.velocity to sink.velocity;
    }
    interface def SafetyInterface {
        end source : SafetyPort;
        end sink : ~SafetyPort;
        flow source.obstacle to sink.obstacle;
    }

    part def Component {
        attribute mass : MassValue;
    }
    part def Chassis :> Component;
    part def DriveModule :> Component {
        port velocityIn : ~VelocityPort;
    }
    part def Battery :> Component {
        attribute capacity : EnergyValue;
        attribute ratedVoltage : ElectricPotentialValue;
        attribute stateOfCharge : Real;
        port chargeIn : ~ChargePort;
    }
    part def NavigationController :> Component {
        port scanIn : ~ScanPort;
        port safetyIn : ~SafetyPort;
        port leftVelocity : VelocityPort;
        port rightVelocity : VelocityPort;
        port radio : ~RadioPort;
    }
    part def Lidar :> Component {
        port scanOut : ScanPort;
    }
    part def SafetyScanner :> Component {
        port safetyOut : SafetyPort;
    }
    part def FleetServer {
        port radio : RadioPort;
    }
    part def ChargingStation {
        port chargeOut : ChargePort;
    }

    calc def OperatingTime {
        doc /* 走行可能時間 = バッテリー容量 / 平均消費電力 */
        in capacity : EnergyValue;
        in averagePower : PowerValue;
        return : DurationValue = capacity / averagePower;
    }
}
