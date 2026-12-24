package DoorStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import DoorDefs::*;
    private import DoorBehavior::*;

    part def DoorController {
        attribute openInhibitSpeed : SpeedValue default 3 ['km/h'];
        attribute openPermitted : Boolean default false;
        attribute vehicleSpeed : SpeedValue default 0 ['km/h'];
        port permission : ~PermissionPort;
        port request : ~RequestPort;
        port detection : ~DetectionPort;
        port position : ~PositionPort;
        port speedIn : ~SpeedPort;
        port drive : DrivePort;
        port announce : AnnouncePort;
        port lamp : LampPort;
        port confirm : ConfirmPort;
    }
    part def DoorDriveMotor {
        attribute voltage : ElectricPotentialValue;
        port drive : ~DrivePort;
    }
    part def PinchSensor {
        attribute detectionForce : ForceValue;
        port detection : DetectionPort;
    }
    part def OpenCloseButton {
        port press : ~PressPort;
        port request : RequestPort;
    }
    part def DoorStateSwitch {
        port position : PositionPort;
    }
    part def StepLamp {
        port lamp : ~LampPort;
    }
    part def OnboardAnnouncer {
        port announce : ~AnnouncePort;
    }

    part def Driver {
        port permission : PermissionPort;
    }
    part def Passenger {
        port press : PressPort;
    }
    part def VehicleDriveController {
        port speedOut : SpeedPort;
        port confirm : ~ConfirmPort;
    }

    part def DoorSystem {
        attribute doorWidth : LengthValue default 1300 [mm];
        attribute openTime : DurationValue default 3 [s];
        attribute closeTime : DurationValue default 3.5 [s];
        attribute doorCount : Integer default 3;
        attribute passengers : Integer default 20;
        attribute timePerPassenger : DurationValue default 2 [s];
        attribute dwellTime : DurationValue = DwellTime(passengers, timePerPassenger, doorCount, openTime, closeTime);

        port permission : ~PermissionPort;
        port press : ~PressPort;
        port speedIn : ~SpeedPort;
        port confirm : ConfirmPort;

        perform action serve : ServeStop;

        part controller : DoorController {
            perform serve.confirmStop;
            perform serve.waitForBoarding;
            perform serve.notifyClosed;
            exhibit state doorModes : DoorStates {
                in attribute :>> speed = controller.vehicleSpeed;
                in attribute :>> openPermitted = controller.openPermitted;
                attribute :>> inhibitSpeed = controller.openInhibitSpeed;
            }
        }
        part motor : DoorDriveMotor {
            attribute :>> voltage = 24 [V];
            perform serve.openDoor;
            perform serve.closeDoor;
        }
        part pinchSensor : PinchSensor {
            attribute :>> detectionForce = 120 [N];
        }
        part button : OpenCloseButton;
        part stateSwitch : DoorStateSwitch;
        part stepLamp : StepLamp;
        part announcer : OnboardAnnouncer {
            perform serve.announceClosing;
        }

        bind permission = controller.permission;
        bind press = button.press;
        bind speedIn = controller.speedIn;
        bind confirm = controller.confirm;

        interface requestLine : RequestInterface connect button.request to controller.request;
        interface detectionLine : DetectionInterface connect pinchSensor.detection to controller.detection;
        interface driveLine : DriveInterface connect controller.drive to motor.drive;
        interface positionLine : PositionInterface connect stateSwitch.position to controller.position;
        interface announceLine : AnnounceInterface connect controller.announce to announcer.announce;
        interface lampLine : LampInterface connect controller.lamp to stepLamp.lamp;
    }

    part tramContext {
        part doorSystem : DoorSystem;
        part driver : Driver;
        part passenger : Passenger;
        part vehicleControl : VehicleDriveController;

        interface permissionLine : PermissionInterface connect driver.permission to doorSystem.permission;
        interface pressLine : PressInterface connect passenger.press to doorSystem.press;
        interface speedLine : SpeedInterface connect vehicleControl.speedOut to doorSystem.speedIn;
        interface confirmLine : ConfirmInterface connect doorSystem.confirm to vehicleControl.confirm;
    }
}
