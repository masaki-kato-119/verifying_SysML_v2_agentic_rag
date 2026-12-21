package SmartLockStructure {
    private import ScalarValues::*;

    port def UnlockRequestPort;
    port def MotorCommandPort;

    interface def UnlockRequestInterface {
        end port smartphonePort : UnlockRequestPort;
        end port wirelessPort : UnlockRequestPort;
    }

    interface def MotorCommandInterface {
        end port controllerPort : MotorCommandPort;
        end port motorPort : MotorCommandPort;
    }

    part def LockMechanism;

    part def Motor {
        port commandPort : MotorCommandPort;
    }

    part def Controller;

    part def FingerprintSensor;

    part def WirelessModule {
        port unlockRequestPort : UnlockRequestPort;
    }

    part def Battery {
        attribute capacity_mAh : Real;
    }

    part def SmartLock {
        part lockMechanism : LockMechanism;
        part motor : Motor;
        part controller : Controller;
        part fingerprintSensor : FingerprintSensor;
        part wirelessModule : WirelessModule;
        part battery : Battery;

        attribute unlockTime_s : Real;
        attribute batteryLife_years : Real;

        port controllerMotorPort : MotorCommandPort;

        interface : MotorCommandInterface
            connect controllerMotorPort to motor.commandPort;
    }

    part def Smartphone {
        port unlockRequestPort : UnlockRequestPort;
    }

    part def SmartLockSystem {
        part smartLock : SmartLock;
        part smartphone : Smartphone;

        interface : UnlockRequestInterface
            connect smartphone.unlockRequestPort to smartLock.wirelessModule.unlockRequestPort;
    }
}
