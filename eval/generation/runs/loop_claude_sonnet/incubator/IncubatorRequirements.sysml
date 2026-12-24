package IncubatorRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import IncubatorStructure::*;

    requirement def AirTemperatureAccuracy {
        doc /* 器内温度を設定値 ±0.5 °C に保つ。 */
        subject incubator : Incubator;
        attribute tolerance : TemperatureDifferenceValue;
        require constraint {
            incubator.airSensor.measuredTemperature - incubator.controller.airTemperatureSetpoint <= tolerance
            and incubator.controller.airTemperatureSetpoint - incubator.airSensor.measuredTemperature <= tolerance
        }
    }
    requirement def OverTemperatureAlarm {
        doc /* 器内温度が 38 °C を超えたら 10 s 以内に警報する。 */
        subject incubator : Incubator;
        attribute temperatureLimit : CelsiusTemperatureValue;
        attribute maximumDelay : DurationValue;
        require constraint {
            incubator.controller.airTemperatureLimit <= temperatureLimit
            and incubator.alarmUnit.alarmDelay <= maximumDelay
        }
    }
    requirement def AlarmLoudness {
        doc /* 警報音量は 65 dB 以上とする。 */
        subject incubator : Incubator;
        attribute minimumVolume;
        require constraint { incubator.alarmUnit.alarmVolume >= minimumVolume }
    }

    requirement <'R-001'> airTemperatureAccuracy : AirTemperatureAccuracy {
        subject incubator : Incubator;
        attribute :>> tolerance = 0.5 [K];
    }
    requirement <'R-002'> overTemperatureAlarm : OverTemperatureAlarm {
        subject incubator : Incubator;
        attribute :>> temperatureLimit = 38.0 ['°C'];
        attribute :>> maximumDelay = 10 [s];
    }
    requirement <'R-003'> alarmLoudness : AlarmLoudness {
        subject incubator : Incubator;
        attribute :>> minimumVolume = 65 [dB];
    }

    satisfy airTemperatureAccuracy by IncubatorStructure::neonatalCareContext.incubator;
    satisfy overTemperatureAlarm by IncubatorStructure::neonatalCareContext.incubator;
    satisfy alarmLoudness by IncubatorStructure::neonatalCareContext.incubator;

    verification def AlarmLoudnessTest {
        subject incubator : Incubator;
        objective {
            verify alarmLoudness;
        }
        return verdict : VerdictKind = PassIf(incubator.alarmUnit.alarmVolume >= alarmLoudness.minimumVolume);
    }
    verification alarmLoudnessTest : AlarmLoudnessTest {
        subject incubator = IncubatorStructure::neonatalCareContext.incubator;
    }
}
