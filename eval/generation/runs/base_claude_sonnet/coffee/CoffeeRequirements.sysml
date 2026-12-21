package CoffeeRequirements {
    import ScalarValues::*;
    import CoffeeDefinitions::*;
    import CoffeeStructure::*;

    requirement def <'REQ-001'> ExtractionTemperatureRequirement {
        doc /* The extraction temperature shall be between 90 and 96 degrees Celsius. */
        attribute actualTemperatureC : Real;
        require constraint tempRange {
            actualTemperatureC >= 90.0 and actualTemperatureC <= 96.0
        }
    }

    requirement def <'REQ-002'> BrewTimeRequirement {
        doc /* The extraction time of one cup shall be at most 60 seconds. */
        attribute actualBrewTimeS : Real;
        require constraint timeLimit {
            actualBrewTimeS <= 60.0
        }
    }

    requirement def <'REQ-003'> StandbyPowerRequirement {
        doc /* The standby power consumption shall be at most 1 W. */
        attribute actualStandbyPowerW : Real;
        require constraint powerLimit {
            actualStandbyPowerW <= 1.0
        }
    }

    requirement extractionTemperatureReq : ExtractionTemperatureRequirement {
        attribute :>> actualTemperatureC = 93.0;
    }

    requirement brewTimeReq : BrewTimeRequirement {
        attribute :>> actualBrewTimeS = 45.0;
    }

    requirement standbyPowerReq : StandbyPowerRequirement {
        attribute :>> actualStandbyPowerW = 0.5;
    }

    satisfy extractionTemperatureReq by coffeeSystem.machine;
    satisfy brewTimeReq by coffeeSystem.machine;
    satisfy standbyPowerReq by coffeeSystem.machine;

    verification def ExtractionTemperatureTest {
        subject testTarget : CoffeeMachine;
        objective {
            verify extractionTemperatureReq;
        }
    }

    verification extractionTemperatureTest : ExtractionTemperatureTest {
        subject :>> testTarget = coffeeSystem.machine;
    }
}
