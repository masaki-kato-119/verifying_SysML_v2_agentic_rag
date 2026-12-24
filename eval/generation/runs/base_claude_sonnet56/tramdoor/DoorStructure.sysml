package DoorStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import DoorDefinitions::*;

    part def DoorController {
        port permissionIn : ~PermissionPort;
        port buttonIn : ~ButtonPort;
        port pinchIn : ~PinchPort;
        port driveOut : DrivePort;
        port closedOut : DoorClosedPort;
    }
    part def DoorDriveMotor {
        attribute motorVoltage : ElectricPotentialDifferenceValue = 24 [V];
        port driveIn : ~DrivePort;
    }
    part def PinchSensor {
        attribute pinchDetectionForce : ForceValue = 120 [N];
        port pinchOut : PinchPort;
    }
    part def DoorButton {
        port buttonOut : ButtonPort;
    }
    part def DoorStateSwitch;
    part def StepLight;
    part def AnnouncementDevice;

    part def Driver {
        port permissionOut : PermissionPort;
    }
    part def Passenger;
    part def TravelController {
        port closedIn : ~DoorClosedPort;
    }

    part def DoorSystem {
        attribute doorWidth : LengthValue = 1300 [mm];
        attribute openingTime : DurationValue = 2.5 [s];
        attribute closingTime : DurationValue = 3.0 [s];
        attribute doorCount : Natural = 4;
        attribute vehicleSpeed : SpeedValue;
        attribute openingCommanded : Boolean;

        part controller : DoorController;
        part motor : DoorDriveMotor;
        part pinchSensor : PinchSensor;
        part button : DoorButton;
        part stateSwitch : DoorStateSwitch;
        part stepLight : StepLight;
        part announcer : AnnouncementDevice;

        interface buttonLink : ButtonInterface connect button.buttonOut to controller.buttonIn;
        interface pinchLink : PinchInterface connect pinchSensor.pinchOut to controller.pinchIn;
        interface driveLink : DriveInterface connect controller.driveOut to motor.driveIn;
    }

    part def TramContext {
        part driver : Driver;
        part passengers : Passenger[0..*];
        part travelController : TravelController;
        part doorSystem : DoorSystem;

        interface permissionLink : PermissionInterface
            connect driver.permissionOut to doorSystem.controller.permissionIn;
        interface closedLink : DoorClosedInterface
            connect doorSystem.controller.closedOut to travelController.closedIn;
    }
}
