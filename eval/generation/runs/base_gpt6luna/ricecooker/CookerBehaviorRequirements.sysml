package CookerBehaviorRequirements {
    public import ScalarValues::*;
    public import CookerStructure::*;

    event def StartEvent;
    event def SoakingTimeElapsedEvent;
    event def BoilingDetectedEvent;
    event def CookingCompleteEvent;
    event def CancelEvent;

    state def RiceCookingStateMachine {
        state Standby;
        state Soaking;
        state Heating;
        state Steaming;
        state KeepingWarm;

        transition startToSoaking
            first Standby
            accept StartEvent
            then Soaking;

        transition soakingToHeating
            first Soaking
            accept SoakingTimeElapsedEvent
            then Heating;

        transition heatingToSteaming
            first Heating
            accept BoilingDetectedEvent
            then Steaming;

        transition steamingToKeepingWarm
            first Steaming
            accept CookingCompleteEvent
            then KeepingWarm;

        transition cancelSoaking
            first Soaking
            accept CancelEvent
            then Standby;

        transition cancelHeating
            first Heating
            accept CancelEvent
            then Standby;

        transition cancelSteaming
            first Steaming
            accept CancelEvent
            then Standby;

        transition cancelKeepingWarm
            first KeepingWarm
            accept CancelEvent
            then Standby;
    }

    part def RiceCookerOperation {
        part cooker : RiceCooker;
        state cooking : RiceCookingStateMachine;
    }

    part cookerUnderTest : RiceCooker;

    requirement <'REQ-TEMP-01'> keepWarmTemperatureRequirement {
        subject cooker : RiceCooker;

        require constraint keepWarmTemperatureRange {
            cooker.keepWarmTemperature >= 70 and
            cooker.keepWarmTemperature <= 75
        }
    }

    satisfy keepWarmTemperatureRequirement by cookerUnderTest;
}
