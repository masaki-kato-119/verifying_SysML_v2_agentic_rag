package PumpRequirements {
    import ScalarValues::*;
    import PumpDefinitions::*;
    import PumpStructure::*;
    import PumpBehavior::*;

    requirement def FlowAccuracyRequirement {
        doc /* 流量精度は ±5 % 以内とする。 */
        attribute maxErrorPercent : Real = 5.0;
        require constraint { pumpSystem.pump.flowAccuracy <= maxErrorPercent }
    }

    requirement def OcclusionDetectionRequirement {
        doc /* 閉塞の検知は 30 s 以内に行う。 */
        attribute maxDetectionSeconds : Real = 30.0;
        attribute detectionTimeSeconds : Real;
        require constraint { detectionTimeSeconds <= maxDetectionSeconds }
    }

    requirement def AlarmVolumeRequirement {
        doc /* 警報音量は 65 dB 以上とする。 */
        attribute minVolumeDb : Real = 65.0;
        require constraint { pumpSystem.pump.alarmVolume >= minVolumeDb }
    }

    requirement flowAccuracyReq : FlowAccuracyRequirement {
        doc /* REQ-001 流量精度 ±5 % */
    }
    requirement occlusionReq : OcclusionDetectionRequirement {
        doc /* REQ-002 閉塞の検知 ≤ 30 s */
    }
    requirement alarmVolumeReq : AlarmVolumeRequirement {
        doc /* REQ-003 警報音量 ≥ 65 dB */
    }

    // 充足
    satisfy flowAccuracyReq by pumpSystem.pump;
    satisfy occlusionReq by pumpSystem.pump.occlusionSensor;
    satisfy alarmVolumeReq by pumpSystem.pump.alarm;

    // 検証
    verification def AlarmVolumeTest {
        subject pumpUnderTest : InfusionPump;
        objective {
            verify alarmVolumeReq;
        }
    }
}
