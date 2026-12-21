package TramDoorSystem {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import TramDoorDefinitions::*;
    import TramDoorCalculation::*;

    part tramDoorContext {
        part driver : Driver;
        part passenger : Passenger;
        part tractionControl : TractionControl;

        part doorSystem : DoorSystem {
            attribute :>> doorCount = 4;

            part doorController : DoorController;
            part doorMotor : DoorMotor {
                attribute :>> motorVoltage = 24.0;
            }
            part pinchSensor : PinchSensor {
                attribute :>> detectionForce = 100 [N];
            }
            part openCloseButton : OpenCloseButton;
            part doorStatusSwitch : DoorStatusSwitch;
            part stepLight : StepLight;
            part announcement : AnnouncementDevice;
            part door : Door[4] {
                attribute :>> doorWidth = 1300 [mm];
                attribute :>> openCloseTime = 3 [s];
            }
        }

        // 接続（インタフェース定義を使う）
        interface driverToController : PermissionInterface connect
            supplier ::> driver.permissionOut to consumer ::> doorSystem.doorController.permissionIn;
        interface buttonToController : RequestInterface connect
            supplier ::> doorSystem.openCloseButton.requestOut to consumer ::> doorSystem.doorController.requestIn;
        interface sensorToController : PinchInterface connect
            supplier ::> doorSystem.pinchSensor.pinchOut to consumer ::> doorSystem.doorController.pinchIn;
        interface controllerToMotor : DriveInterface connect
            supplier ::> doorSystem.doorController.driveOut to consumer ::> doorSystem.doorMotor.driveIn;
        interface controllerToTraction : ClosedConfirmInterface connect
            supplier ::> doorSystem.doorController.closedOut to consumer ::> tractionControl.closedIn;
        interface tractionToController : SpeedInterface connect
            supplier ::> tractionControl.speedOut to consumer ::> doorSystem.doorController.speedIn;

        // 計算の利用例
        attribute stopTimeAtStation : DurationValue =
            StopDuration(passengerCount = 40, timePerPassenger = 1.5 [s], doorCount = 4);
    }
}
