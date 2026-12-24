package ParkingStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import ParkingDefinitions::*;
    private import ParkingBehavior::*;

    part def Lifter {
        attribute liftingSpeed : SpeedValue;
        port drive : ~DrivePort;
    }
    part def Turntable {
        port drive : ~DrivePort;
    }
    part def TraverseCarriage {
        port drive : ~DrivePort;
    }
    part def Pallet {
        attribute dimensions : PalletDimensions;
    }
    part def EntranceGate;
    part def VehicleSensor {
        port detectionOut : DetectionPort;
    }
    part def ControlBoard {
        port requestIn : ~RequestPort;
        port detectionIn : ~DetectionPort;
        port lifterDrive : DrivePort;
        port turntableDrive : DrivePort;
        port carriageDrive : DrivePort;
        port monitoring : MonitoringPort;
    }
    part def OperationPanel {
        port requestOut : RequestPort;
    }

    part def User;
    part def Vehicle {
        attribute vehicleMass : MassValue;
    }
    part def ManagementOffice {
        port monitoring : ~MonitoringPort;
    }

    part def ParkingTower {
        attribute capacity : Natural default 50;
        attribute storedCount : Natural default 0;
        attribute maxVehicleMass : MassValue default 2000 [kg];
        attribute averageHandlingTime : DurationValue default 110 [s];
        attribute simultaneousDeviceCount : Natural default 1;
        attribute personAtGate : Boolean default false;
        attribute equipmentMoving : Boolean default false;

        part lifter : Lifter {
            attribute :>> liftingSpeed = 60 [m / min];
            perform retrieveVehicle.transportPallet;
        }
        part turntable : Turntable {
            perform retrieveVehicle.turnVehicle;
        }
        part carriage : TraverseCarriage;
        part pallets : Pallet[1..*] {
            attribute :>> dimensions {
                attribute :>> palletLength = 5300 [mm];
                attribute :>> palletWidth = 2050 [mm];
                attribute :>> palletHeight = 1600 [mm];
            }
        }
        part gate : EntranceGate {
            perform retrieveVehicle.confirmExit;
        }
        part sensor : VehicleSensor;
        part controller : ControlBoard {
            perform retrieveVehicle.acceptRequest;
            perform retrieveVehicle.locatePallet;
        }
        part panel : OperationPanel;

        interface : RequestInterface connect panel.requestOut to controller.requestIn;
        interface : DetectionInterface connect sensor.detectionOut to controller.detectionIn;
        interface : DriveInterface connect controller.lifterDrive to lifter.drive;
        interface : DriveInterface connect controller.turntableDrive to turntable.drive;
        interface : DriveInterface connect controller.carriageDrive to carriage.drive;

        perform action retrieveVehicle : RetrieveVehicle;

        exhibit state operatingState : ParkingStates {
            attribute :>> isFull = storedCount >= capacity;
        }
    }

    part def ParkingSystem {
        part tower : ParkingTower;
        part user : User[0..*];
        part vehicle : Vehicle[0..*];
        part office : ManagementOffice;

        interface : MonitoringInterface connect tower.controller.monitoring to office.monitoring;
    }

    part parkingSystem : ParkingSystem;
}
