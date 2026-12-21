package ElevatorBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import ElevatorDefinitions::*;
    import ElevatorStructure::*;

    // ---- 計算: 階間の移動時間 ----
    calc def TravelTime {
        in distance : LengthValue;
        in speed : SpeedValue;
        return time : DurationValue = distance / speed;
    }

    // ---- アクション ----
    action def ReceiveCall {
        in item call : CallRequest;
        out item request : CallRequest;
    }
    action def DecideDestination {
        in item request : CallRequest;
        out attribute destination : Integer;
    }
    action def Travel {
        in attribute destination : Integer;
        out item arrival : ArrivalSignal;
    }
    action def OperateDoor {
        in item arrival : ArrivalSignal;
        out attribute opened : Boolean;
    }

    action def RespondToCall {
        in item call : CallRequest;
        out attribute doorCycleDone : Boolean;

        action receive : ReceiveCall {
            in item call;
            out item request;
        }
        action decide : DecideDestination {
            in item request;
            out attribute destination;
        }
        action move : Travel {
            in attribute destination;
            out item arrival;
        }
        action doors : OperateDoor {
            in item arrival;
            out attribute opened;
        }

        bind call = receive.call;
        flow receive.request to decide.request;
        flow decide.destination to move.destination;
        flow move.arrival to doors.arrival;
        bind doors.opened = doorCycleDone;

        first start;
        then receive;
        then decide;
        then move;
        then doors;
        then done;
    }

    // ---- perform による割り当て ----
    part elevatorBehavior : ElevatorSystem {
        perform action respond : RespondToCall;
    }

    // ---- 状態機械 ----
    state def CarStates {
        entry action initial;
        state stopped;
        state movingUp;
        state movingDown;
        state doorOpen;
        state emergencyStop;

        transition initialToStopped
            first initial
            then stopped;

        transition stoppedToUp
            first stopped
            accept upCommand : CallRequest
            then movingUp;

        transition stoppedToDown
            first stopped
            accept downCommand : CallRequest
            then movingDown;

        transition upToDoorOpen
            first movingUp
            accept arrivalUp : ArrivalSignal
            then doorOpen;

        transition downToDoorOpen
            first movingDown
            accept arrivalDown : ArrivalSignal
            then doorOpen;

        transition doorOpenToStopped
            first doorOpen
            accept doorClosed : DoorCommand
            then stopped;

        transition upToEmergency
            first movingUp
            accept overSpeedUp : OverSpeedSignal
            then emergencyStop;

        transition downToEmergency
            first movingDown
            accept overSpeedDown : OverSpeedSignal
            then emergencyStop;
    }

    part carBehavior : Car {
        exhibit state carState : CarStates;
    }
}
