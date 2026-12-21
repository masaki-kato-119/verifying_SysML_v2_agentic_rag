package GateBehaviorRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import GateStructure::*;

    event def CardInsufficient;
    event def InvalidCard;
    event def PersonPassageConfirmed;
    event def NoCardIntrusion;

    state def DoorStateMachine {
        state OpenForPassage;
        state ClosedBlocking;
        state Warning;

        transition insufficientBalance
            first OpenForPassage accept CardInsufficient then ClosedBlocking;

        transition invalidCard
            first OpenForPassage accept InvalidCard then ClosedBlocking;

        transition intrusionWithoutCard
            first OpenForPassage accept NoCardIntrusion then Warning;

        transition passageConfirmedFromClosed
            first ClosedBlocking accept PersonPassageConfirmed then OpenForPassage;

        transition passageConfirmedFromWarning
            first Warning accept PersonPassageConfirmed then OpenForPassage;
    }

    requirement def <'REQ-01'> CardDecisionLatencyRequirement {
        subject gate : Turnstile;
        attribute maximumDecisionTime : Real = 0.2 [s];

        require constraint decisionWithinDeadline {
            gate.cardDecisionTime <= maximumDecisionTime
        }
    }

    requirement def <'REQ-02'> PassengerThroughputRequirement {
        subject gate : Turnstile;
        attribute minimumPeoplePerMinute : Real = 60.0;

        require constraint meetsMinimumThroughput {
            gate.peoplePerMinute >= minimumPeoplePerMinute
        }
    }

    part gateSystem : StationGateSystem;

    requirement cardDecisionLatency : CardDecisionLatencyRequirement;
    requirement passengerThroughput : PassengerThroughputRequirement;

    satisfy cardDecisionLatency by gateSystem.turnstile;
    satisfy passengerThroughput by gateSystem.turnstile;

    verification def CardDecisionLatencyVerification {
        subject gate : Turnstile;
        objective {
            gate.cardDecisionTime <= 0.2 [s]
        }
    }

    verification cardDecisionLatencyVerification : CardDecisionLatencyVerification;

    verify cardDecisionLatency by cardDecisionLatencyVerification;
}
