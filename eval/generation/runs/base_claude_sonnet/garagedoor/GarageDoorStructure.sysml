package GarageDoorStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // 信号の型
    item def OperationSignal;
    item def DriveCommand;

    // ポート定義
    port def OperationSignalPort {
        out item signal : OperationSignal;
    }

    port def DriveCommandPort {
        out item command : DriveCommand;
    }

    // インタフェース定義
    interface def OperationSignalInterface {
        end remoteSide : OperationSignalPort;
        end receiverSide : ~OperationSignalPort;
    }

    interface def DriveCommandInterface {
        end controllerSide : DriveCommandPort;
        end motorSide : ~DriveCommandPort;
    }

    // 部品定義
    part def Shutter {
        attribute openCloseTime : DurationValue;
        attribute shutterHeight : LengthValue;
    }

    part def Motor {
        port driveIn : ~DriveCommandPort;
    }

    part def Controller {
        port signalIn : ~OperationSignalPort;
        port driveOut : DriveCommandPort;
    }

    part def ObstacleSensor;

    part def RemoteReceiver {
        port signalIn : ~OperationSignalPort;
    }

    part def UpperLimitSwitch;

    part def LowerLimitSwitch;

    // 外部のリモコン
    part def RemoteControl {
        port signalOut : OperationSignalPort;
    }

    // シャッター装置
    part def ShutterDevice {
        part shutter : Shutter;
        part motor : Motor;
        part controller : Controller;
        part obstacleSensor : ObstacleSensor;
        part remoteReceiver : RemoteReceiver;
        part upperLimitSwitch : UpperLimitSwitch;
        part lowerLimitSwitch : LowerLimitSwitch;

        // 制御器 -> モーター
        interface driveLink : DriveCommandInterface connect
            controllerSide ::> controller.driveOut to
            motorSide ::> motor.driveIn;
    }

    // 外部のリモコンを含むシステム全体
    part def ShutterSystem {
        part remote : RemoteControl;
        part device : ShutterDevice;

        // リモコン -> リモコン受信機
        interface operationLink : OperationSignalInterface connect
            remoteSide ::> remote.signalOut to
            receiverSide ::> device.remoteReceiver.signalIn;
    }
}
