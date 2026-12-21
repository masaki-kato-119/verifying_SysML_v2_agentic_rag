package DoorConfiguration {
    import ScalarValues::*;
    import DoorDefinitions::*;
    import DoorBehavior::*;
    import DoorStates::*;
    import DoorRequirements::*;

    part def DoorSystemContext {
        part driver : Driver;
        part passengers : Passenger;
        part vehicleMotionController : VehicleMotionController;

        part doorSystem : DoorSystem {
            attribute doorWidth_mm = 1300.0;
            attribute openingTime_s = 3.5;
            attribute detectionForce_N = 120.0;
            attribute motorVoltage_V = 24.0;
            attribute doorCount = 2;

            perform boardingService : StopForBoardingAction;
            state doorLifecycle : DoorLifecycle;
        }

        interface driverPermitLink : DriverPermitInterface
            connect driver.permit to doorSystem.controller.driverPermit;

        interface buttonRequestLink : ButtonRequestInterface
            connect doorSystem.buttons.request to doorSystem.controller.buttonRequest;

        interface pinchDetectionLink : PinchDetectionInterface
            connect doorSystem.pinchSensor.detection to doorSystem.controller.pinchDetection;

        interface motorDriveLink : MotorDriveInterface
            connect doorSystem.controller.motorDrive to doorSystem.motor.command;

        interface vehicleConfirmationLink : VehicleConfirmationInterface
            connect doorSystem.controller.vehicleConfirmation to vehicleMotionController.doorStatus;

        interface stepLightLink : StepLightInterface
            connect doorSystem.controller.stepLight to doorSystem.stepLight.command;

        interface announcementLink : AnnouncementInterface
            connect doorSystem.controller.announcement to doorSystem.announcementDevice.announcement;

        interface doorStatusLink : DoorStatusInterface
            connect doorSystem.statusSwitch.status to doorSystem.controller.doorStatus;

        requirement pinchForce : PinchForceRequirement;
        requirement closingTime : ClosingTimeRequirement;
        requirement movingTrainInterlock : MovingTrainInterlockRequirement;

        satisfy pinchForce by doorSystem.pinchSensor;
        satisfy closingTime by doorSystem.controller;
        satisfy movingTrainInterlock by doorSystem.controller;

        verify pinchForce by PinchForceVerification;
    }
}
