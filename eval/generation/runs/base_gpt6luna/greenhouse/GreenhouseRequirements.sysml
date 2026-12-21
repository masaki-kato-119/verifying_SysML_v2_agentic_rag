package GreenhouseRequirements {
    private import ScalarValues::*;
    private import GreenhouseTypes::*;
    private import GreenhouseStructure::*;

    requirement def TemperatureControlRequirement {
        attribute id = "GH-REQ-001";
        subject greenhouse : GreenhouseControlSystem;

        attribute actualTemperature : TemperatureC;
        attribute setpointTemperature : TemperatureC;

        require constraint temperatureWithinBand {
            actualTemperature >= setpointTemperature - 2.0;
            actualTemperature <= setpointTemperature + 2.0;
        }
    }

    requirement def CO2LimitRequirement {
        attribute id = "GH-REQ-002";
        subject greenhouse : GreenhouseControlSystem;

        attribute co2Concentration : CO2ConcentrationPpm;

        require constraint co2BelowLimit {
            co2Concentration <= 1500.0;
        }
    }

    requirement def PowerLossAlarmRequirement {
        attribute id = "GH-REQ-003";
        subject greenhouse : GreenhouseControlSystem;

        attribute alarmTime : TimeMinutes;

        require constraint alarmWithinTenMinutes {
            alarmTime <= 10.0;
        }
    }

    part greenhouseUnderVerification : GreenhouseControlSystem;

    requirement temperatureControl : TemperatureControlRequirement;
    requirement co2Limit : CO2LimitRequirement;
    requirement powerLossAlarm : PowerLossAlarmRequirement;

    satisfy temperatureControl by greenhouseUnderVerification;
    satisfy co2Limit by greenhouseUnderVerification;
    satisfy powerLossAlarm by greenhouseUnderVerification;

    verification def VerifyPowerLossAlarm {
        subject greenhouse : GreenhouseControlSystem;
        objective {
            verify that a power-loss condition causes an alarm to reach the grower
            within 10 minutes.
        }
    }

    verification powerLossAlarmVerification : VerifyPowerLossAlarm;
    verify powerLossAlarm by powerLossAlarmVerification;
}
