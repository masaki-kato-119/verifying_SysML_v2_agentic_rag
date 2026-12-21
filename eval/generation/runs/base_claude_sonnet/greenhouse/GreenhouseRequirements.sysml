package GreenhouseRequirements {
    import ScalarValues::*;
    import GreenhouseDefs::*;
    import GreenhouseStructure::*;

    requirement def TemperatureHoldRequirement {
        attribute actualTemperature : Celsius;
        attribute targetTemperature : Celsius;
        doc /* 室温を設定値 ±2 °C に保つ。 */
        require constraint {
            actualTemperature - targetTemperature <= 2.0
            and targetTemperature - actualTemperature <= 2.0
        }
    }

    requirement def Co2LimitRequirement {
        attribute actualCo2 : Ppm;
        doc /* CO2 濃度を 1500 ppm 以下に保つ。 */
        require constraint { actualCo2 <= 1500.0 }
    }

    requirement def PowerFailAlarmRequirement {
        attribute alarmDelayMinutes : Real;
        doc /* 停電時に 10 分以内に警報を出す。 */
        require constraint { alarmDelayMinutes <= 10.0 }
    }

    requirement <'REQ-001'> temperatureHold : TemperatureHoldRequirement;
    requirement <'REQ-002'> co2Limit : Co2LimitRequirement;
    requirement <'REQ-003'> powerFailAlarm : PowerFailAlarmRequirement;

    satisfy requirement temperatureHold by greenhouse.controlUnit;
    satisfy requirement co2Limit by greenhouse.controlUnit;
    satisfy requirement powerFailAlarm by greenhouse.controlUnit;

    verification def PowerFailAlarmTest {
        objective {
            verify requirement powerFailAlarm;
        }
    }

    verification powerFailAlarmTest : PowerFailAlarmTest;
}
