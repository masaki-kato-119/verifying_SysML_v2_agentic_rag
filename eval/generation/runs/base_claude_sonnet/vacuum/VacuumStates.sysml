package VacuumStates {
    import VacuumDefinitions::*;

    state def VacuumStateMachine {
        entry action initial;

        state idle;
        state cleaning;
        state returning;
        state charging;
        state error;

        transition initial_to_idle
            first initial
            then idle;

        transition idle_to_cleaning
            first idle
            accept StartEvent
            then cleaning;

        transition cleaning_to_returning
            first cleaning
            accept LowBatteryEvent
            then returning;

        transition returning_to_charging
            first returning
            accept DockReachedEvent
            then charging;

        transition charging_to_idle
            first charging
            accept FullChargeEvent
            then idle;

        transition cleaning_to_error
            first cleaning
            accept BrushJamEvent
            then error;

        transition error_to_idle
            first error
            accept ResolvedEvent
            then idle;
    }
}
