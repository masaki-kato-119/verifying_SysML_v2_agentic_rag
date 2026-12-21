package PumpRequirements {
    private import ScalarValues::*;
    private import PumpDefinitions::*;
    private import PumpStructure::*;

    requirement def FlowAccuracyRequirement {
        subject pump : InfusionPump;
        require constraint flowAccuracyLimit {
            pump.flowAccuracy_percent <= 5.0;
        }
    }

    requirement def OcclusionDetectionRequirement {
        subject pump : InfusionPump;
        require constraint occlusionDetectionLimit {
            pump.occlusionDetectionTime_s <= 30.0;
        }
    }

    requirement def AlarmSoundLevelRequirement {
        subject pump : InfusionPump;
        require constraint alarmSoundLevelLimit {
            pump.alarmSoundLevel_dB >= 65.0;
        }
    }

    requirement <'REQ-001'> flowAccuracy : FlowAccuracyRequirement;
    requirement <'REQ-002'> occlusionDetection : OcclusionDetectionRequirement;
    requirement <'REQ-003'> alarmSoundLevel : AlarmSoundLevelRequirement;

    verification def VerifyAlarmSoundLevel {
        subject pump : InfusionPump;
        attribute measuredSoundLevel_dB : Real;
    }

    part def QualifiedInfusionPump :> InfusionPump {
        attribute occlusionDetectionTime_s : Real;

        satisfy flowAccuracy;
        satisfy occlusionDetection;
        satisfy alarmSoundLevel;
    }

    verify alarmSoundLevel by VerifyAlarmSoundLevel;
}
