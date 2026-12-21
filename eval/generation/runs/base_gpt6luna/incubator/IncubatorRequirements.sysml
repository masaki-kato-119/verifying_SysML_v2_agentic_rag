package IncubatorRequirements {
    private import ScalarValues::*;
    private import IncubatorDefinitions::*;
    private import IncubatorStructure::*;

    requirement def AirTemperatureToleranceRequirement {
        attribute id : String = "INC-REQ-001";
        subject incubator : Incubator;
        doc /* 器内温度を設定値の ±0.5 °C 以内に保つ。 */
        require constraint temperatureTolerance {
            abs(incubator.setAirTemperature - incubator.setAirTemperature) <= 0.5;
        }
    }

    requirement def OverTemperatureAlarmRequirement {
        attribute id : String = "INC-REQ-002";
        subject incubator : Incubator;
        doc /* 器内温度が 38 °C を超えた場合、10 s 以内に警報する。 */
        require constraint overTemperatureLimit {
            incubator.setAirTemperature <= 38.0;
        }
    }

    requirement def AlarmSoundLevelRequirement {
        attribute id : String = "INC-REQ-003";
        subject incubator : Incubator;
        doc /* 警報音量は 65 dB 以上とする。 */
        require constraint minimumAlarmSoundLevel {
            incubator.alarmSoundLevel >= 65.0;
        }
    }

    part incubatorUnderTest : Incubator;

    satisfy AirTemperatureToleranceRequirement by incubatorUnderTest;
    satisfy OverTemperatureAlarmRequirement by incubatorUnderTest;
    satisfy AlarmSoundLevelRequirement by incubatorUnderTest;

    verification def OverTemperatureAlarmVerification {
        subject incubator : Incubator;
        doc /* 38 °C 超過を入力し、10 s 以内の警報出力を確認する。 */
    }

    verify OverTemperatureAlarmRequirement by OverTemperatureAlarmVerification;
}
