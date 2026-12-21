package SmartLockBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import SmartLockStructure::*;

    // --- 振る舞い ---
    item def Credential {
        attribute fingerprintData : String;
    }

    item def AuthResult {
        attribute authenticated : Boolean;
    }

    item def UnlockNotice {
        attribute message : String;
    }

    action def AuthenticateUser {
        in item credential : Credential;
        out item authResult : AuthResult;
    }

    action def DriveMotor {
        in item authResult : AuthResult;
        out item driveCommand : DriveCommand;
    }

    action def NotifyUnlocked {
        in item driveCommand : DriveCommand;
        out item notice : UnlockNotice;
    }

    action def Unlock {
        in item credential : Credential;
        out item notice : UnlockNotice;

        action authenticate : AuthenticateUser {
            in item credential;
            out item authResult;
        }
        action drive : DriveMotor {
            in item authResult;
            out item driveCommand;
        }
        action notify : NotifyUnlocked {
            in item driveCommand;
            out item notice;
        }

        bind credential = authenticate.credential;
        flow authenticate.authResult to drive.authResult;
        flow drive.driveCommand to notify.driveCommand;
        bind notice = notify.notice;

        first start;
        then authenticate;
        then drive;
        then notify;
        then done;
    }

    // --- 制御器への割り当て ---
    part def SmartLockWithBehavior :> SmartLock {
        perform action unlock : Unlock;
    }

    part lockSystem : SmartLockSystem;

    // perform で制御器に割り当てる
    part controllerAssignment : Controller {
        perform action unlockAction : Unlock;
    }

    // --- 要求 ---
    requirement def <'REQ-1'> UnlockTimeRequirement {
        doc /* 認証から解錠まで 2 s 以内であること。 */
        attribute authToUnlockTime : DurationValue;
        attribute maxTime : DurationValue = 2 [s];
        require constraint {
            doc /* 認証から解錠までの時間が上限以下 */
            authToUnlockTime <= maxTime
        }
    }

    requirement def <'REQ-2'> BatteryLifeRequirement {
        doc /* 電池で 1 年以上動くこと。 */
        attribute operatingTime : DurationValue;
        attribute minTime : DurationValue = 31536000 [s];
        require constraint {
            doc /* 電池での動作時間が下限以上 */
            operatingTime >= minTime
        }
    }

    requirement unlockTimeReq : UnlockTimeRequirement;
    requirement batteryLifeReq : BatteryLifeRequirement;

    // --- 充足 ---
    satisfy unlockTimeReq by lockSystem.smartLock;
    satisfy batteryLifeReq by lockSystem.smartLock.battery;
}
