package IncubatorRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import IncubatorStructure::*;

    requirement def <'INC-REQ-001'> AirTemperatureStability {
        doc /* 器内温度を設定値 ±0.5 °C に保つ。 */
        subject incubator : Incubator;
        require constraint {
            incubator.measuredAirTemperature - incubator.setAirTemperature <= 0.5 [SI::'°C']
            and incubator.setAirTemperature - incubator.measuredAirTemperature <= 0.5 [SI::'°C']
        }
    }

    requirement def <'INC-REQ-002'> OverTemperatureAlarm {
        doc /* 器内温度が 38 °C を超えたら 10 s 以内に警報する。 */
        subject incubator : Incubator;
        require constraint {
            incubator.overTemperatureAlarmDelay <= 10.0 [SI::s]
        }
    }

    requirement def <'INC-REQ-003'> AlarmLoudness {
        doc /* 警報音量は 65 dB 以上とする。 */
        subject incubator : Incubator;
        require constraint {
            incubator.alarm.alarmVolume_dB >= 65.0
        }
    }

    requirement airTemperatureStability : AirTemperatureStability;
    requirement overTemperatureAlarm : OverTemperatureAlarm;
    requirement alarmLoudness : AlarmLoudness;

    satisfy airTemperatureStability by incubatorContext.incubator;
    satisfy overTemperatureAlarm by incubatorContext.incubator;
    satisfy alarmLoudness by incubatorContext.incubator;

    verification def OverTemperatureAlarmTest {
        doc /* 器内温度を 38 °C 超にして、警報が出るまでの時間を測定する。 */
        subject testedIncubator : Incubator;
        objective {
            verify overTemperatureAlarm;
        }
        return verdict : VerdictKind =
            if testedIncubator.overTemperatureAlarmDelay <= 10.0 [SI::s] ? VerdictKind::pass
            else VerdictKind::fail;
    }

    verification overTemperatureAlarmTest : OverTemperatureAlarmTest {
        subject testedIncubator = incubatorContext.incubator;
    }
}
