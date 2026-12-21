package ParkingStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import ParkingDefinitions::*;

    part def User;
    part def Vehicle;

    part def LiftDevice {
        port drive : DriveCommandInPort;
    }

    part def TurningDevice {
        port drive : DriveCommandInPort;
    }

    part def TraversingCart {
        port drive : DriveCommandInPort;
    }

    part def Pallet {
        attribute length : ISQ::LengthValue = 5200 [SI::mm];
        attribute width : ISQ::LengthValue = 2000 [SI::mm];
    }

    part def Gate;
    part def VehicleDetectionSensor {
        port detection : SensorDetectionPort;
    }

    part def ControlPanel {
        port operatorCommands : ControllerCommandPort;
        port sensorInput : ControllerDetectionPort;
        port liftDrive : DriveCommandOutPort;
        port turningDrive : DriveCommandOutPort;
        port cartDrive : DriveCommandOutPort;
        port officeLink : ControllerOfficePort;
    }

    part def OperatorPanel {
        port commands : OperatorCommandPort;
    }

    part def ManagementOffice {
        port systemLink : OfficeControllerPort;
    }

    part def ParkingSystem {
        attribute capacityCars : Integer = 120;
        attribute liftSpeed : ISQ::SpeedValue = 10 [SI::m / SI::min];
        attribute maximumVehicleMass : ISQ::MassValue = 2000 [SI::kg];
        attribute averageTransactionTime : ISQ::TimeValue = 90 [SI::s];
        attribute concurrentExitLines : Integer = 2;

        part lift : LiftDevice;
        part turningDevice : TurningDevice;
        part traversingCart : TraversingCart;
        part pallets : Pallet[120];
        part entryGate : Gate;
        part exitGate : Gate;
        part vehicleSensor : VehicleDetectionSensor;
        part controlPanel : ControlPanel;
        part operatorPanel : OperatorPanel;
        part managementOffice : ManagementOffice;

        part user : User;
        part vehicle : Vehicle;

        interface operatorController : OperatorControllerInterface
            connect operatorPanel.commands to controlPanel.operatorCommands;

        interface sensorController : SensorControllerInterface
            connect vehicleSensor.detection to controlPanel.sensorInput;

        interface liftController : ControllerDriveInterface
            connect controlPanel.liftDrive to lift.drive;

        interface turningController : ControllerDriveInterface
            connect controlPanel.turningDrive to turningDevice.drive;

        interface cartController : ControllerDriveInterface
            connect controlPanel.cartDrive to traversingCart.drive;

        interface officeConnection : ControllerOfficeInterface
            connect controlPanel.officeLink to managementOffice.systemLink;
    }
}
