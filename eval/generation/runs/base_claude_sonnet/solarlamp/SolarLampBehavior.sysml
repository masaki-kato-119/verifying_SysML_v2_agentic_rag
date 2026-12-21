package SolarLampBehavior {
    import ScalarValues::*;
    import SolarLampStructure::*;

    attribute def DarkEvent;
    attribute def BrightEvent;
    attribute def PersonDetectedEvent;
    attribute def TimeoutEvent;

    state def LampStates {
        entry action initial;
        then state off_daytime;

        state off_daytime;
        state dimmed;
        state fullOn;

        transition off_to_dim
            first off_daytime
            accept DarkEvent
            then dimmed;

        transition dim_to_full
            first dimmed
            accept PersonDetectedEvent
            then fullOn;

        transition full_to_dim
            first fullOn
            accept TimeoutEvent
            then dimmed;

        transition dim_to_off
            first dimmed
            accept BrightEvent
            then off_daytime;

        transition full_to_off
            first fullOn
            accept BrightEvent
            then off_daytime;
    }

    part def LampControl {
        exhibit state lampStates : LampStates;
    }

    calc def AutonomyDays {
        in capacityWh : Real;
        in consumptionW : Real;
        in hoursPerNight : Real;
        return days : Real = capacityWh / (consumptionW * hoursPerNight);
    }

    requirement def AutonomyRequirement {
        doc /* The street light shall operate for at least 3 nights without sunlight. */
        attribute requiredDays : Real;
        require constraint { requiredDays >= 3.0 }
    }
}
