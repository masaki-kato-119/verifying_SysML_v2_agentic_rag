package TowerStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import TowerDefs::*;
    private import TowerBehavior::*;

    part def LiftDevice {
        attribute liftSpeed : SpeedValue;
        port drive : ~DrivePort;
    }
    part def Turntable {
        port drive : ~DrivePort;
    }
    part def TraverseCarriage {
        port drive : ~DrivePort;
    }
    part def Pallet {
        attribute length : LengthValue;
        attribute width : LengthValue;
        attribute height : LengthValue;
    }
    part def Gate;
    part def VehicleSensor {
        port presenceInput : ~PresencePort;
        port detection : DetectionPort;
    }
    part def ControlPanel {
        port request : ~RequestPort;
        port detection : ~DetectionPort;
        port liftDrive : DrivePort;
        port turnDrive : DrivePort;
        port carriageDrive : DrivePort;
        port office : OfficeLinkPort;
    }
    part def OperationPanel {
        port operation : ~OperationPort;
        port request : RequestPort;
    }

    part def User {
        port operation : OperationPort;
    }
    part def Vehicle {
        attribute mass : MassValue;
        port presence : PresencePort;
    }
    part def ManagementOffice {
        port link : ~OfficeLinkPort;
    }

    part def ParkingTower {
        attribute capacity : Natural default 40;
        attribute storedCount : Natural default 0;
        attribute maxVehicleMass : MassValue default 2000 [kg];
        attribute averageCycleTime : DurationValue default 110 [s];
        attribute parallelUnits : Natural default 1;
        attribute personAtGate : Boolean default false;
        attribute deviceMoving : Boolean default false;
        attribute entryInProgress : Boolean default false;
        attribute exitInProgress : Boolean default false;
        attribute hourlyRetrievals : Real = HourlyRetrievals(averageCycleTime, parallelUnits);

        port userOperation : ~OperationPort;
        port vehiclePresence : ~PresencePort;
        port officeLink : OfficeLinkPort;

        perform action retrieve : RetrieveVehicle;

        part lift : LiftDevice {
            attribute :>> liftSpeed = 30 [m/min];
            perform retrieve.transportPallet;
        }
        part turntable : Turntable {
            perform retrieve.turnVehicle;
        }
        part carriage : TraverseCarriage;
        part pallets : Pallet [40] {
            attribute :>> length = 5300 [mm];
            attribute :>> width = 2000 [mm];
            attribute :>> height = 1600 [mm];
        }
        part gate : Gate {
            perform retrieve.openGate;
        }
        part sensor : VehicleSensor;
        part controller : ControlPanel {
            perform retrieve.locatePallet;
        }
        part panel : OperationPanel {
            perform retrieve.acceptRequest;
        }

        bind userOperation = panel.operation;
        bind vehiclePresence = sensor.presenceInput;
        bind officeLink = controller.office;

        interface requestLine : RequestInterface connect panel.request to controller.request;
        interface detectionLine : DetectionInterface connect sensor.detection to controller.detection;
        interface liftLine : DriveInterface connect controller.liftDrive to lift.drive;
        interface turnLine : DriveInterface connect controller.turnDrive to turntable.drive;
        interface carriageLine : DriveInterface connect controller.carriageDrive to carriage.drive;

        exhibit state modes : TowerStates {
            in attribute :>> isFull = storedCount >= capacity;
            in attribute :>> entryInProgress = ParkingTower::entryInProgress;
            in attribute :>> exitInProgress = ParkingTower::exitInProgress;
        }
    }

    part parkingContext {
        part tower : ParkingTower;
        part user : User;
        part vehicle : Vehicle;
        part office : ManagementOffice;

        interface userLine : OperationInterface connect user.operation to tower.userOperation;
        interface vehicleLine : PresenceInterface connect vehicle.presence to tower.vehiclePresence;
        interface officeLine : OfficeInterface connect tower.officeLink to office.link;
    }
}
