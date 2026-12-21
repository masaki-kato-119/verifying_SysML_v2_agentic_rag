package SmartLockStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    // --- 値・アイテム ---
    attribute def MilliAmpereHour :> ScalarValues::Real;

    item def UnlockRequest {
        attribute token : String;
    }

    item def DriveCommand {
        attribute direction : String;
    }

    // --- ポート定義 ---
    port def UnlockRequestPort {
        out item request : UnlockRequest;
    }

    port def DriveCommandPort {
        out item command : DriveCommand;
    }

    // --- インタフェース定義 ---
    interface def UnlockRequestInterface {
        end phoneSide : UnlockRequestPort;
        end radioSide : ~UnlockRequestPort;
    }

    interface def DriveCommandInterface {
        end controllerSide : DriveCommandPort;
        end motorSide : ~DriveCommandPort;
    }

    // --- 部品定義 ---
    part def LockMechanism;

    part def Motor {
        port driveIn : ~DriveCommandPort;
    }

    part def Controller {
        port driveOut : DriveCommandPort;
        port requestIn : ~UnlockRequestPort;
    }

    part def FingerprintSensor;

    part def WirelessModule {
        port requestIn : ~UnlockRequestPort;
    }

    part def Battery {
        attribute capacity : MilliAmpereHour;
    }

    part def SmartPhone {
        port requestOut : UnlockRequestPort;
    }

    part def SmartLock {
        attribute lockTime : DurationValue;

        part lockMechanism : LockMechanism;
        part motor : Motor;
        part controller : Controller;
        part fingerprintSensor : FingerprintSensor;
        part wirelessModule : WirelessModule;
        part battery : Battery;

        interface driveLink : DriveCommandInterface connect
            controllerSide ::> controller.driveOut to motorSide ::> motor.driveIn;
    }

    part def SmartLockSystem {
        part smartLock : SmartLock;
        part smartPhone : SmartPhone;

        interface unlockLink : UnlockRequestInterface connect
            phoneSide ::> smartPhone.requestOut to radioSide ::> smartLock.wirelessModule.requestIn;
    }
}
