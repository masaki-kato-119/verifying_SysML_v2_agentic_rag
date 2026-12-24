package RiceCookerBehavior {
    private import ISQ::*;
    private import SI::*;
    private import RiceCookerStructure::*;

    item def StartSignal;
    item def CancelSignal;

    state def CookingStates {
        in attribute temperature : CelsiusTemperatureValue;
        attribute boilingTemperature : CelsiusTemperatureValue default 100 ['°C'];
        attribute soakDuration : DurationValue default 30 [min];
        attribute steamDuration : DurationValue default 15 [min];

        entry; then idle;
        state idle;
        state soaking;
        state heating;
        state steaming;
        state keepingWarm;

        transition startCooking first idle accept StartSignal then soaking;
        transition soakDone first soaking accept after soakDuration then heating;
        transition boilDetected first heating if temperature >= boilingTemperature then steaming;
        transition steamDone first steaming accept after steamDuration then keepingWarm;

        transition cancelSoaking first soaking accept CancelSignal then idle;
        transition cancelHeating first heating accept CancelSignal then idle;
        transition cancelSteaming first steaming accept CancelSignal then idle;
        transition cancelKeepingWarm first keepingWarm accept CancelSignal then idle;
    }

    requirement def KeepWarmTemperatureRequirement {
        doc /* 保温温度を 70〜75 °C に保つ。 */
        subject cooker : RiceCooker;
        attribute minTemperature : CelsiusTemperatureValue;
        attribute maxTemperature : CelsiusTemperatureValue;
        require constraint {
            cooker.controller.keepWarmTemperature >= minTemperature
            and cooker.controller.keepWarmTemperature <= maxTemperature
        }
    }
    requirement <'R-001'> keepWarmRange : KeepWarmTemperatureRequirement {
        subject cooker : RiceCooker;
        attribute :>> minTemperature = 70 ['°C'];
        attribute :>> maxTemperature = 75 ['°C'];
    }
    satisfy keepWarmRange by kitchen.cooker;
}
