package ShutterStructure {
    private import ISQ::*;
    private import SI::*;

    item def OperationSignal;
    item def MotorDriveCommand;

    port def RemoteOperationOutputPort {
        out item operation : OperationSignal;
    }

    port def ReceiverOperationInputPort {
        in item operation : OperationSignal;
    }

    port def ControllerDriveOutputPort {
        out item driveCommand : MotorDriveCommand;
    }

    port def MotorDriveInputPort {
        in item driveCommand : MotorDriveCommand;
    }

    interface def RemoteOperationInterface {
        end port source : RemoteOperationOutputPort;
        end port target : ReceiverOperationInputPort;
    }

    interface def MotorDriveInterface {
        end port source : ControllerDriveOutputPort;
        end port target : MotorDriveInputPort;
    }

    part def Shutter {
        attribute height : LengthValue;
        attribute openingTime : TimeValue;
        attribute closingTime : TimeValue;
    }

    part def Motor {
        port driveInput : MotorDriveInputPort;
    }

    part def Controller {
        port driveOutput : ControllerDriveOutputPort;
        attribute obstacleReversalTime : TimeValue;
    }

    part def ObstacleSensor;
    part def RemoteControlReceiver {
        port operationInput : ReceiverOperationInputPort;
    }
    part def UpperLimitSwitch;
    part def LowerLimitSwitch;

    part def RemoteControl {
        port operationOutput : RemoteOperationOutputPort;
    }

    part def ShutterSystem {
        part shutter : Shutter;
        part motor : Motor;
        part controller : Controller;
        part obstacleSensor : ObstacleSensor;
        part receiver : RemoteControlReceiver;
        part upperLimitSwitch : UpperLimitSwitch;
        part lowerLimitSwitch : LowerLimitSwitch;
        part remoteControl : RemoteControl;

        interface remoteOperationConnection : RemoteOperationInterface
            connect remoteControl.operationOutput to receiver.operationInput;

        interface motorDriveConnection : MotorDriveInterface
            connect controller.driveOutput to motor.driveInput;
    }
}
