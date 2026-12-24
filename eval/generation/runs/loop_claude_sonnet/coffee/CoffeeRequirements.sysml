package CoffeeRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import CoffeeStructure::*;

    requirement def ExtractionTemperatureRequirement {
        doc /* 抽出温度は下限以上かつ上限以下とする。 */
        subject machine : CoffeeMachine;
        attribute minTemperature : CelsiusTemperatureValue;
        attribute maxTemperature : CelsiusTemperatureValue;
        require constraint {
            machine.brewUnit.extractionTemperature >= minTemperature
                and machine.brewUnit.extractionTemperature <= maxTemperature
        }
    }
    requirement def BrewTimeRequirement {
        doc /* 1 杯の抽出時間は上限以下とする。 */
        subject machine : CoffeeMachine;
        attribute timeLimit : DurationValue;
        require constraint { machine.brewTime <= timeLimit }
    }
    requirement def StandbyPowerRequirement {
        doc /* 待機電力は上限以下とする。 */
        subject machine : CoffeeMachine;
        attribute powerLimit : PowerValue;
        require constraint { machine.standbyPower <= powerLimit }
    }

    requirement <'R-001'> extractionTemperature : ExtractionTemperatureRequirement {
        subject machine : CoffeeMachine;
        attribute :>> minTemperature = 90 ['°C'];
        attribute :>> maxTemperature = 96 ['°C'];
    }
    requirement <'R-002'> brewTimeLimit : BrewTimeRequirement {
        subject machine : CoffeeMachine;
        attribute :>> timeLimit = 60 [s];
    }
    requirement <'R-003'> standbyPowerLimit : StandbyPowerRequirement {
        subject machine : CoffeeMachine;
        attribute :>> powerLimit = 1 [W];
    }

    satisfy extractionTemperature by coffeeSystem.machine;
    satisfy brewTimeLimit by coffeeSystem.machine;
    satisfy standbyPowerLimit by coffeeSystem.machine;

    verification def BrewTimeTest {
        subject machine : CoffeeMachine;
        objective {
            verify brewTimeLimit;
        }
        attribute passed : Boolean = machine.brewTime <= brewTimeLimit.timeLimit;
    }
}
