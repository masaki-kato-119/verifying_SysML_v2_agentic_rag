package TicketGateBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import TicketGateStructure::*;

    attribute def InsufficientBalance;
    attribute def InvalidCard;
    attribute def PassageConfirmed;
    attribute def IntrusionWithoutCard;

    state def DoorStates {
        entry; then open;

        state open;
        state closed;
        state warning;

        transition openToClosedByBalance
            first open
            accept InsufficientBalance
            then closed;
        transition openToClosedByInvalidCard
            first open
            accept InvalidCard
            then closed;
        transition closedToOpen
            first closed
            accept PassageConfirmed
            then open;
        transition openToWarning
            first open
            accept IntrusionWithoutCard
            then warning;
        transition warningToOpen
            first warning
            accept PassageConfirmed
            then open;
    }

    part station : StationContext {
        part :>> gate {
            attribute :>> passageTime = 0.8 [s];
            attribute :>> judgementTime = 0.15 [s];

            part :>> door {
                attribute :>> closingTime = 0.3 [s];
                exhibit state doorStates : DoorStates;
            }
        }
    }

    requirement def <'REQ-001'> JudgementTimeRequirement {
        doc /* カードをかざしてから判定まで 0.2 s 以内であること。 */
        subject gate : TicketGate;
        require constraint { gate.judgementTime <= 0.2 [s] }
    }

    requirement def <'REQ-002'> ThroughputRequirement {
        doc /* 1 分に 60 人以上通せること（1 人あたりの通過時間が 1 s 以下）。 */
        subject gate : TicketGate;
        require constraint { gate.passageTime * 60 <= 60 [s] }
    }

    requirement judgementTimeReq : JudgementTimeRequirement;
    requirement throughputReq : ThroughputRequirement;

    satisfy judgementTimeReq by station.gate;
    satisfy throughputReq by station.gate;

    verification def JudgementTimeTest {
        subject gate : TicketGate;
        objective {
            verify judgementTimeReq;
        }
        return verdict : VerdictKind = PassIf(gate.judgementTime <= 0.2 [s]);
    }

    verification judgementTimeTest : JudgementTimeTest {
        subject gate = station.gate;
    }
}
