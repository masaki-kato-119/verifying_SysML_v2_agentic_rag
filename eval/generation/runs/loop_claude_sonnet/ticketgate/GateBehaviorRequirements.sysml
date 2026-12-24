package GateBehaviorRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import GateStructure::*;

    item def InsufficientBalance;
    item def InvalidCard;
    item def PassageConfirmed;
    item def IntrusionWithoutCard;

    state def GateDoorStates {
        entry; then opened;
        state opened;
        state blocked;
        state warning;

        transition blockBalance first opened accept InsufficientBalance then blocked;
        transition blockInvalid first opened accept InvalidCard then blocked;
        transition reopen first blocked accept PassageConfirmed then opened;
        transition intrude first opened accept IntrusionWithoutCard then warning;
        transition intrudeBlocked first blocked accept IntrusionWithoutCard then warning;
        transition clearWarning first warning accept PassageConfirmed then opened;
    }

    requirement def JudgementTimeRequirement {
        doc /* カードをかざしてから判定まで 0.2 s 以内とする。 */
        subject gate : TicketGate;
        attribute maxJudgementTime : DurationValue;
        require constraint { gate.judgementTime <= maxJudgementTime }
    }
    requirement def ThroughputRequirement {
        doc /* 1 分に 60 人以上を通せること。 */
        subject gate : TicketGate;
        attribute minPersonsPerMinute : Real;
        require constraint { gate.passTime * minPersonsPerMinute <= 60.0 [s] }
    }

    requirement <'R-001'> judgementTimeReq : JudgementTimeRequirement {
        subject gate : TicketGate;
        attribute :>> maxJudgementTime = 0.2 [s];
    }
    requirement <'R-002'> throughputReq : ThroughputRequirement {
        subject gate : TicketGate;
        attribute :>> minPersonsPerMinute = 60.0;
    }

    satisfy judgementTimeReq by station.gate;
    satisfy throughputReq by station.gate;

    verification def JudgementTimeTest {
        subject gate : TicketGate;
        objective {
            verify judgementTimeReq;
        }
        return verdict : VerdictKind = PassIf(gate.judgementTime <= judgementTimeReq.maxJudgementTime);
    }
    verification judgementTimeTest : JudgementTimeTest {
        subject gate = station.gate;
    }
}
