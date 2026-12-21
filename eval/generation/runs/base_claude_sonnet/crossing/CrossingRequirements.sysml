package CrossingRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import CrossingDefinitions::*;
    import CrossingStructure::*;
    import CrossingBehavior::*;

    // ---- 計算: 必要な検知距離 ----
    calc def RequiredDetectionDistance {
        in maxSpeed : SpeedValue;
        in closeTime : DurationValue;
        in margin : DurationValue;
        return requiredDistance : LengthValue = maxSpeed * (closeTime + margin);
    }

    // 列車 33 m/s、遮断完了 20 s、余裕 30 s
    calc requiredDistanceCalc : RequiredDetectionDistance {
        in maxSpeed = train.maxSpeed;
        in closeTime = crossingSystem.warningToCloseTime;
        in margin = 30 [s];
    }

    // ---- 要求 ----
    requirement def ClosureBeforeArrival {
        doc /* 列車の踏切到達の 30 s 以上前に遮断を完了する。 */
        attribute closeTime : DurationValue;
        attribute leadTime : DurationValue;
        require constraint { closeTime + 30 [s] <= leadTime }
    }

    requirement def AlarmVolume {
        doc /* 警報音量は 70 dB 以上とする。 */
        attribute volume : Real;
        require constraint { volume >= 70 }
    }

    requirement def BackupOperation {
        doc /* 停電時にも 1 時間以上動作を継続する。 */
        attribute operatingTime : DurationValue;
        require constraint { operatingTime >= 3600 [s] }
    }

    requirement closureRequirement : ClosureBeforeArrival {
        attribute :>> closeTime = crossingSystem.warningToCloseTime;
        attribute :>> leadTime = 60 [s];
    }
    requirement volumeRequirement : AlarmVolume {
        attribute :>> volume = crossingSystem.alarmSounder.volume;
    }
    requirement backupRequirement : BackupOperation {
        attribute :>> operatingTime = 3600 [s];
    }

    // ---- 充足 ----
    satisfy closureRequirement by crossingSystem.controller;
    satisfy volumeRequirement by crossingSystem.alarmSounder;
    satisfy backupRequirement by crossingSystem.battery;

    // ---- 検証 ----
    verification def AlarmVolumeTest {
        subject crossing : LevelCrossing;
        objective {
            verify volumeRequirement;
        }
    }
    part def VolumeTestBench;
}
