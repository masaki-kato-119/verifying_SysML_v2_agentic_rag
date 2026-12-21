package SmartLockBehaviorRequirements {
    private import ScalarValues::*;
    private import SmartLockStructure::*;

    action def AuthenticateUser {
        in credentialValid : Boolean;
        out authenticated : Boolean;
    }

    action def DriveMotor;

    action def NotifyUnlock;

    action def Unlock {
        in credentialValid : Boolean;
        out unlocked : Boolean;

        action authenticate : AuthenticateUser;
        action driveMotor : DriveMotor;
        action notifyUnlock : NotifyUnlock;

        first start then authenticate;
        authenticate then driveMotor;
        driveMotor then notifyUnlock;
        notifyUnlock then done;
    }

    part def SmartLockBehavior {
        part controller : Controller {
            perform action unlock : Unlock;
        }
    }

    requirement <'REQ-001'> unlockWithin2Seconds {
        subject system : SmartLockSystem;
        require constraint {
            system.smartLock.unlockTime_s <= 2.0
        }
    }

    requirement <'REQ-002'> batteryLastsAtLeastOneYear {
        subject system : SmartLockSystem;
        require constraint {
            system.smartLock.batteryLife_years >= 1.0
        }
    }

    part def SmartLockVerification {
        part system : SmartLockSystem;

        satisfy requirement unlockWithin2Seconds by system;
        satisfy requirement batteryLastsAtLeastOneYear by system;
    }
}
