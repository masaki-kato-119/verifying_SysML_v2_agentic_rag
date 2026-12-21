package DoorDefinitions {
    import ScalarValues::*;

    item def OpenPermit;
    item def ClosePermit;
    item def DoorOpenRequest;
    item def DoorCloseRequest;
    item def ObstacleDetection;
    item def MotorDriveCommand;
    item def DoorClosedConfirmation;
    item def StepLightCommand;
    item def AnnouncementCommand;
    item def DoorStatus;

    port def DriverPermitPort {
        out item openPermit : OpenPermit;
        out item closePermit : ClosePermit;
    }

    port def ControllerDriverPermitPort {
        in item openPermit : OpenPermit;
        in item closePermit : ClosePermit;
    }

    port def DoorButtonPort {
        out item openRequest : DoorOpenRequest;
        out item closeRequest : DoorCloseRequest;
    }

    port def ControllerButtonPort {
        in item openRequest : DoorOpenRequest;
        in item closeRequest : DoorCloseRequest;
    }

    port def PinchSensorPort {
        out item obstacle : ObstacleDetection;
    }

    port def ControllerPinchSensorPort {
        in item obstacle : ObstacleDetection;
    }

    port def ControllerMotorPort {
        out item driveCommand : MotorDriveCommand;
    }

    port def MotorCommandPort {
        in item driveCommand : MotorDriveCommand;
    }

    port def ControllerVehiclePort {
        out item closedConfirmation : DoorClosedConfirmation;
    }

    port def VehicleDoorPort {
        in item closedConfirmation : DoorClosedConfirmation;
    }

    port def ControllerLightPort {
        out item lightCommand : StepLightCommand;
    }

    port def StepLightPort {
        in item lightCommand : StepLightCommand;
    }

    port def ControllerAnnouncementPort {
        out item announcement : AnnouncementCommand;
    }

    port def AnnouncementPort {
        in item announcement : AnnouncementCommand;
    }

    port def DoorStatusPort {
        out item status : DoorStatus;
    }

    port def ControllerStatusPort {
        in item status : DoorStatus;
    }

    interface def DriverPermitInterface {
        end port driver : DriverPermitPort;
        end port controller : ControllerDriverPermitPort;
    }

    interface def ButtonRequestInterface {
        end port button : DoorButtonPort;
        end port controller : ControllerButtonPort;
    }

    interface def PinchDetectionInterface {
        end port sensor : PinchSensorPort;
        end port controller : ControllerPinchSensorPort;
    }

    interface def MotorDriveInterface {
        end port controller : ControllerMotorPort;
        end port motor : MotorCommandPort;
    }

    interface def VehicleConfirmationInterface {
        end port controller : ControllerVehiclePort;
        end port vehicle : VehicleDoorPort;
    }

    interface def StepLightInterface {
        end port controller : ControllerLightPort;
        end port light : StepLightPort;
    }

    interface def AnnouncementInterface {
        end port controller : ControllerAnnouncementPort;
        end port announcer : AnnouncementPort;
    }

    interface def DoorStatusInterface {
        end port statusSwitch : DoorStatusPort;
        end port controller : ControllerStatusPort;
    }

    part def Driver {
        port permit : DriverPermitPort;
    }

    part def Passenger;

    part def VehicleMotionController {
        attribute speed_kmh : Real;
        port doorStatus : VehicleDoorPort;
    }

    part def DoorController {
        port driverPermit : ControllerDriverPermitPort;
        port buttonRequest : ControllerButtonPort;
        port pinchDetection : ControllerPinchSensorPort;
        port motorDrive : ControllerMotorPort;
        port vehicleConfirmation : ControllerVehiclePort;
        port stepLight : ControllerLightPort;
        port announcement : ControllerAnnouncementPort;
        port doorStatus : ControllerStatusPort;
    }

    part def DoorMotor {
        attribute motorVoltage_V : Real;
        port command : MotorCommandPort;
    }

    part def PinchDetectionSensor {
        attribute detectionForce_N : Real;
        port detection : PinchSensorPort;
    }

    part def DoorButton {
        port request : DoorButtonPort;
    }

    part def DoorStatusSwitch {
        port status : DoorStatusPort;
    }

    part def StepLight {
        port command : StepLightPort;
    }

    part def InVehicleAnnouncementDevice {
        port announcement : AnnouncementPort;
    }

    part def DoorSystem {
        attribute doorWidth_mm : Real;
        attribute openingTime_s : Real;
        attribute detectionForce_N : Real;
        attribute motorVoltage_V : Real;
        attribute doorCount : Integer;

        part controller : DoorController;
        part motor : DoorMotor;
        part pinchSensor : PinchDetectionSensor;
        part buttons : DoorButton;
        part statusSwitch : DoorStatusSwitch;
        part stepLight : StepLight;
        part announcementDevice : InVehicleAnnouncementDevice;
    }
}
