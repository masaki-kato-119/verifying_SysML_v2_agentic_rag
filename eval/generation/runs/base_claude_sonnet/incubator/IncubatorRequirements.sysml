package IncubatorRequirements {
    import IncubatorDefinitions::*;
    import IncubatorStructure::*;
    import IncubatorBehavior::*;
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    requirement def AirTemperatureAccuracyRequirement {
        doc /* 器内温度を設定値 ±0.5 °C に保つ。 */
        attribute tolerance : TemperatureDifferenceValue = 0.5 [SI::K];
        in attribute measuredAirTemp : ThermodynamicTemperatureValue;
        in attribute setAirTemp : ThermodynamicTemperatureValue;
    }

    requirement def OverTemperatureAlarmRequirement {
        doc /* 器内温度が 38 °C を超えたら 10 s 以内に警報する。 */
        attribute limitTemp : ThermodynamicTemperatureValue = 38.0 [SI::'°C'];
        attribute alarmDeadline : DurationValue = 10.0 [s];
        in attribute alarmDelay : DurationValue;
        require constraint { alarmDelay <= alarmDeadline }
    }

    requirement def AlarmVolumeRequirement {
        doc /* 警報音量は 65 dB 以上とする。 */
        attribute minVolume : DecibelLevel = 65;
        in attribute alarmVolume : DecibelLevel;
        require constraint { alarmVolume >= minVolume }
    }

    requirement airTempAccuracy : AirTemperatureAccuracyRequirement {
        doc /* 器内温度を設定値 ±0.5 °C に保つ。 */
        attribute :>> tolerance = 0.5 [SI::K];
        subject incubator : Incubator;
    }
    requirement overTempAlarm : OverTemperatureAlarmRequirement {
        doc /* 器内温度が 38 °C を超えたら 10 s 以内に警報する。 */
        subject incubator : Incubator;
    }
    requirement alarmVolumeReq : AlarmVolumeRequirement {
        doc /* 警報音量 ≥ 65 dB。 */
        subject incubator : Incubator;
    }

    // 充足関係
    satisfy requirement airTempAccuracy by incubatorSystem.incubator.controller;
    satisfy requirement overTempAlarm by incubatorSystem.incubator.controller;
    satisfy requirement alarmVolumeReq by incubatorSystem.incubator.alarm;

    // 検証
    verification def AlarmVolumeVerification {
        subject incubator : Incubator;
        objective {
            verify alarmVolumeReq;
        }
        action measureVolume;
        action compareToLimit;
        first start;
        then measureVolume;
        then compareToLimit;
        then done;
    }
}
