package KettleBehaviorAndRequirements {
    import ScalarValues::*;
    import KettleStructure::*;

    occurrence def SwitchTurnedOn;
    occurrence def SwitchSelectedKeepWarm;
    occurrence def SwitchTurnedOff;
    occurrence def BoilingThresholdReached;
    occurrence def DryBoilDetected;

    state def KettleStateMachine {
        state Off;
        state Heating;
        state KeepWarm;

        transition switchOn
            first Off
            accept SwitchTurnedOn
            then Heating;

        transition thresholdReached
            first Heating
            accept BoilingThresholdReached
            then Off;

        transition dryBoil
            first Heating
            accept DryBoilDetected
            then Off;

        transition selectKeepWarm
            first Off
            accept SwitchSelectedKeepWarm
            then KeepWarm;

        transition turnOffFromKeepWarm
            first KeepWarm
            accept SwitchTurnedOff
            then Off;
    }

    calc def BoilTimeCalculation {
        doc /* Inputs: water volume in L, temperature rise in °C,
               heater power in W, and dimensionless efficiency.
               Assumes water density of 1 kg/L and specific heat
               capacity of 4186 J/(kg·°C). The result is in seconds. */
        in attribute waterVolumeL : Real;
        in attribute temperatureRiseCelsius : Real;
        in attribute heaterPowerW : Real;
        in attribute efficiency : Real;

        return (waterVolumeL * 4186.0 * temperatureRiseCelsius)
            / (heaterPowerW * efficiency);
    }

    requirement def BoilOneLiterInFiveMinutes {
        doc /* Requirement ID: KTL-REQ-001 */
        attribute requirementId : String = "KTL-REQ-001";
        subject system : KettleSystem;

        require constraint boilWithinFiveMinutes {
            system.kettle.capacityL >= 1.0 and
            ((1.0 * 4186.0 * 80.0) /
                (system.kettle.heater.heaterPowerW * 0.9)) <= 300.0
        }
    }

    part def KettleSystemWithBehavior :> KettleSystem {
        state kettleState : KettleStateMachine;

        satisfy requirement boilRequirement : BoilOneLiterInFiveMinutes;
    }
}
