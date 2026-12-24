package AgvStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import AgvDefs::*;
    private import AgvBehavior::*;

    part def Agv {
        port radio : ~RadioPort;
        port chargeInlet : ~ChargePort;

        part chassis : Chassis {
            attribute :>> mass = 60 [kg];
            perform transport.transfer;
        }
        part leftDrive : DriveModule {
            attribute :>> mass = 12 [kg];
            perform transport.travel;
        }
        part rightDrive : DriveModule {
            attribute :>> mass = 12 [kg];
            perform transport.travel;
        }
        part battery : Battery {
            attribute :>> mass = 30 [kg];
            attribute :>> capacity = 2000 [W*h];
            attribute :>> ratedVoltage = 48 [V];
            attribute :>> stateOfCharge default 0.8;
        }
        part controller : NavigationController {
            attribute :>> mass = 3 [kg];
            perform transport.receive;
            perform transport.plan;
            perform transport.notify;
        }
        part lidar : Lidar {
            attribute :>> mass = 1 [kg];
        }
        part scanner : SafetyScanner {
            attribute :>> mass = 2 [kg];
        }

        attribute maxPayload : MassValue = 100 [kg];
        attribute curbMass : MassValue = chassis.mass + leftDrive.mass + rightDrive.mass
            + battery.mass + controller.mass + lidar.mass + scanner.mass;
        attribute totalMass : MassValue = curbMass + maxPayload;
        attribute maxSpeed : SpeedValue = 1.5 [m/s];
        attribute averagePower : PowerValue = 200 [W];
        attribute operatingTime : DurationValue = OperatingTime(battery.capacity, averagePower);

        bind radio = controller.radio;
        bind chargeInlet = battery.chargeIn;
        interface scanLink : ScanInterface connect lidar.scanOut to controller.scanIn;
        interface safetyLink : SafetyInterface connect scanner.safetyOut to controller.safetyIn;
        interface leftLink : VelocityInterface connect controller.leftVelocity to leftDrive.velocityIn;
        interface rightLink : VelocityInterface connect controller.rightVelocity to rightDrive.velocityIn;

        perform action transport : ExecuteTransport;
        exhibit state modes : AgvStates {
            in attribute :>> batteryLevel = battery.stateOfCharge;
        }
    }

    part agvSystem {
        part server : FleetServer;
        part station : ChargingStation;
        part agv : Agv;
        interface radioLink : RadioInterface connect server.radio to agv.radio;
        interface chargeLink : ChargeInterface connect station.chargeOut to agv.chargeInlet;
    }
}
