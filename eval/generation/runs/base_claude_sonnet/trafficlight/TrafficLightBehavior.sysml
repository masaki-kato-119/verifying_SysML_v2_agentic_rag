package TrafficLightBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import TrafficLightStructure::*;

    attribute def PedestrianRequest;
    attribute def TimeUp;

    state def ControllerStates {
        in attribute greenTime : TimeValue;
        in attribute yellowTime : TimeValue;
        in attribute pedestrianGreenTime : TimeValue;
        in attribute blinkTime : TimeValue;

        entry; then vehicleGreen;

        state vehicleGreen;
        state vehicleYellow;
        state vehicleRedPedestrianGreen;
        state pedestrianBlink;

        transition greenToYellow
            first vehicleGreen
            accept PedestrianRequest
            then vehicleYellow;
        transition yellowToRed
            first vehicleYellow
            accept after yellowTime
            then vehicleRedPedestrianGreen;
        transition redToBlink
            first vehicleRedPedestrianGreen
            accept after pedestrianGreenTime
            then pedestrianBlink;
        transition blinkToGreen
            first pedestrianBlink
            accept after blinkTime
            then vehicleGreen;
    }

    requirement def MinimumDurationRequirement {
        attribute actualDuration : TimeValue;
        attribute minimumDuration : TimeValue;
        require constraint { actualDuration >= minimumDuration }
    }

    requirement vehicleYellowMin : MinimumDurationRequirement {
        doc /* 車両黄は 3 s 以上 */
        attribute :>> minimumDuration = 3 [s];
        attribute :>> actualDuration;
    }

    requirement pedestrianGreenMin : MinimumDurationRequirement {
        doc /* 歩行者青は 10 s 以上 */
        attribute :>> minimumDuration = 10 [s];
        attribute :>> actualDuration;
    }

    part trafficLightSystem : TrafficLightSystem;

    satisfy requirement vehicleYellowMin by trafficLightSystem.controller {
        attribute :>> actualDuration = trafficLightSystem.controller.yellowTime;
    }
    satisfy requirement pedestrianGreenMin by trafficLightSystem.controller {
        attribute :>> actualDuration = trafficLightSystem.controller.pedestrianGreenTime;
    }
}
