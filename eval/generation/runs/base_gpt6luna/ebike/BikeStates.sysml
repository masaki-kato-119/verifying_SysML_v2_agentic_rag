package BikeStates {
    private import ScalarValues::*;

    state def AssistStateMachine {
        attribute speed_kmh : Real;
        attribute batteryRemaining_Wh : Real;

        state Stopped;
        state Assisting;
        state AssistStoppedForOverspeed;
        state Charging;
        state Fault;

        transition startAssist
            first Stopped
            if batteryRemaining_Wh > 0 and speed_kmh <= 24
            then Assisting;

        transition overspeed
            first Assisting
            if speed_kmh > 24
            then AssistStoppedForOverspeed;

        transition speedBackWithinLimit
            first AssistStoppedForOverspeed
            if speed_kmh <= 24 and batteryRemaining_Wh > 0
            then Assisting;

        transition batteryEmpty
            first Assisting
            if batteryRemaining_Wh <= 0
            then Stopped;

        transition batteryEmptyAfterOverspeed
            first AssistStoppedForOverspeed
            if batteryRemaining_Wh <= 0
            then Stopped;

        transition beginCharging
            first Stopped
            then Charging;

        transition chargingComplete
            first Charging
            if batteryRemaining_Wh > 0
            then Stopped;

        transition faultDetected
            first Assisting
            then Fault;

        transition faultFromStopped
            first Stopped
            then Fault;
    }
}
