package ElevatorRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import ElevatorDefinitions::*;
    import ElevatorStructure::*;
    import ElevatorBehavior::*;

    requirement def LoadLimitRequirement {
        doc /* 積載量は 1000 kg 以下とする。 */
        attribute loadLimit : MassValue;
        attribute maxLoad : MassValue = 1000 [kg];
        require constraint { loadLimit <= maxLoad }
    }

    requirement def RatedSpeedRequirement {
        doc /* 定格速度は 1.75 m/s 以下とする。 */
        attribute ratedSpeed : SpeedValue;
        attribute maxSpeed : SpeedValue = 1.75 [m/s];
        require constraint { ratedSpeed <= maxSpeed }
    }

    requirement def LevelingErrorRequirement {
        doc /* 着床誤差は 10 mm 以下とする。 */
        attribute levelingError : LengthValue;
        attribute maxError : LengthValue = 10 [mm];
        require constraint { levelingError <= maxError }
    }

    requirement loadLimitReq : LoadLimitRequirement {
        attribute :>> loadLimit = ElevatorStructure::building.elevator.loadLimit;
    }
    requirement ratedSpeedReq : RatedSpeedRequirement {
        attribute :>> ratedSpeed = ElevatorStructure::building.elevator.ratedSpeed;
    }
    requirement levelingErrorReq : LevelingErrorRequirement;

    // 充足
    satisfy requirement loadLimitReq by ElevatorStructure::building.elevator;
    satisfy requirement ratedSpeedReq by ElevatorStructure::building.elevator;

    // 検証
    verification def SpeedVerification {
        objective {
            verify ratedSpeedReq;
        }
        subject testTarget : ElevatorSystem;
        return verdict : VerdictKind;
    }
}
