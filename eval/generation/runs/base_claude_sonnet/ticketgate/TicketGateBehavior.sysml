package TicketGateBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import TicketGateStructure::*;

    // ---- 状態機械で受け取る事象 ----
    item def InsufficientBalance;
    item def InvalidCard;
    item def PassageDetected;
    item def IntrusionWithoutCard;
    item def ResetByStaff;

    state def DoorStates {
        entry; then open;

        state open;      // 開（通過待ち）
        state closed;    // 閉（遮断）
        state warning;   // 警告

        transition open_to_closed_balance
            first open
            accept InsufficientBalance
            then closed;

        transition open_to_closed_invalid
            first open
            accept InvalidCard
            then closed;

        transition closed_to_open
            first closed
            accept PassageDetected
            then open;

        transition open_to_warning
            first open
            accept IntrusionWithoutCard
            then warning;

        transition warning_to_open
            first warning
            accept ResetByStaff
            then open;
    }

    part doorBehavior : Door {
        exhibit state doorStates : DoorStates;
    }

    // ---- 制約定義 ----
    constraint def ResponseTimeConstraint {
        in decisionTime : TimeValue;
        in limit : TimeValue;
        decisionTime <= limit
    }

    constraint def ThroughputConstraint {
        in passageTime : TimeValue;
        in limit : TimeValue;
        passageTime <= limit
    }

    // ---- 要求定義 ----
    requirement def ResponseTimeRequirement {
        doc /* カードをかざしてから判定まで 0.2 s 以内であること。 */
        subject gate : TicketGate;
        attribute maxResponse : TimeValue = 0.2 [s];
        require constraint responseLimit : ResponseTimeConstraint {
            in decisionTime = gate.decisionTime;
            in limit = maxResponse;
        }
    }

    requirement def ThroughputRequirement {
        doc /* 1 分に 60 人以上通せること（1 人あたりの通過時間が 1 s 以下）。 */
        subject gate : TicketGate;
        attribute minPeoplePerMinute : Integer = 60;
        attribute maxPassageTime : TimeValue = 1 [s];
        require constraint throughputLimit : ThroughputConstraint {
            in passageTime = gate.passageTime;
            in limit = maxPassageTime;
        }
    }

    // ---- 要求（ID 付き）----
    requirement <'REQ-001'> responseTimeReq : ResponseTimeRequirement;
    requirement <'REQ-002'> throughputReq : ThroughputRequirement;

    // ---- 充足 ----
    part ticketGate : TicketGate;

    satisfy responseTimeReq by ticketGate;
    satisfy throughputReq by ticketGate;

    // ---- 検証 ----
    verification def ResponseTimeVerification {
        subject testedGate : TicketGate;
        objective {
            verify responseTimeReq;
        }
    }

    part responseTimeTest : ResponseTimeVerification;
}
