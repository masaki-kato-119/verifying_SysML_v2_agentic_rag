package ParkingStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import ParkingDefinitions::*;

    part def ParkingSystem :> ParkingTower {
        part lift : LiftUnit;
        part turntable : TurntableUnit;
        part cart : TraverseCart;
        part pallets : Pallet[1..*];
        part gate : EntryExitGate;
        part sensor : VehicleSensor;
        part controller : ControlPanel;
        part panel : OperationPanel;

        // 操作盤 → 制御盤
        interface panelToController : RequestInterface
            connect source ::> panel.request to target ::> controller.request;
        // 車両検知センサー → 制御盤
        interface sensorToController : DetectionInterface
            connect source ::> sensor.detect to target ::> controller.detect;
        // 制御盤 → 各装置
        interface controllerToLift : DriveInterface
            connect source ::> controller.liftDrive to target ::> lift.drive;
        interface controllerToTurntable : DriveInterface
            connect source ::> controller.turnDrive to target ::> turntable.drive;
        interface controllerToCart : DriveInterface
            connect source ::> controller.traverseDrive to target ::> cart.drive;
    }

    part def ParkingSite {
        part tower : ParkingSystem {
            attribute :>> capacity = 40;
            attribute :>> liftSpeed = 30;
            attribute :>> maxVehicleMass = 2000 [kg];
            attribute :>> avgIOTime = 90;
        }
        part office : ManagementOffice;
        part user : User;
        part vehicle : Vehicle;

        // 制御盤 ⇔ 管理事務所
        interface controllerToOffice : StatusInterface
            connect source ::> tower.controller.office to target ::> office.status;
    }

    part parkingSite : ParkingSite;

    part standardPallet : Pallet {
        attribute :>> size : Dimensions {
            attribute :>> length = 5500 [mm];
            attribute :>> width = 2000 [mm];
            attribute :>> height = 1600 [mm];
        }
    }
}
