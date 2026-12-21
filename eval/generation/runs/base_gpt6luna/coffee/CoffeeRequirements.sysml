package CoffeeRequirements {
    import ScalarValues::*;
    private import CoffeeStructure::*;
    private import CoffeeStates::*;

    requirement def ExtractionTemperatureRequirement {
        subject system : CoffeeSystem;
        require constraint temperatureInRange {
            system.machine.extractionTemperature_C >= 90 and
            system.machine.extractionTemperature_C <= 96
        }
    }

    requirement def ExtractionTimeRequirement {
        subject system : CoffeeSystem;
        require constraint extractionWithinOneMinute {
            system.machine.extractionTime_s <= 60
        }
    }

    requirement def StandbyPowerRequirement {
        subject system : CoffeeSystem;
        require constraint standbyPowerLimit {
            system.machine.standbyPower_W <= 1
        }
    }

    requirement <'REQ-001'> extractionTemperature :
        ExtractionTemperatureRequirement;

    requirement <'REQ-002'> extractionTime :
        ExtractionTimeRequirement;

    requirement <'REQ-003'> standbyPower :
        StandbyPowerRequirement;

    part system : CoffeeSystem;

    satisfy extractionTemperature by system.machine;
    satisfy extractionTime by system.machine;
    satisfy standbyPower by system.machine;

    verification def VerifyExtractionTemperature {
        subject system : CoffeeSystem;
        objective extractionTemperature;
    }

    verification <'VER-001'> verifyExtractionTemperature :
        VerifyExtractionTemperature;

    verify extractionTemperature by verifyExtractionTemperature;

    calc def PreheatTimeCalculation {
        in attribute waterVolume_L : Real;
        in attribute heaterPower_W : Real;
        in attribute initialTemperature_C : Real;
        in attribute targetTemperature_C : Real;
        return attribute preheatTime_s : Real;

        assert constraint preheatTimeFormula {
            preheatTime_s ==
                waterVolume_L * 4180 * (targetTemperature_C - initialTemperature_C) /
                heaterPower_W
        }
    }

    calc preheatTime : PreheatTimeCalculation {
        in waterVolume_L = 1.0;
        in heaterPower_W = 1500.0;
        in initialTemperature_C = 20.0;
        in targetTemperature_C = 93.0;
    }
}
