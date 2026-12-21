package TramDoorBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import TramDoorDefinitions::*;
    import TramDoorSystem::*;

    // ---- アクション ----
    action def ConfirmStop {
        in speedKmh : Real;
        out stopped : Boolean;
    }
    action def OpenDoor {
        in stopped : Boolean;
        out opened : Boolean;
    }
    action def WaitBoarding {
        in opened : Boolean;
        out boardingDone : Boolean;
    }
    action def AnnounceClosing {
        in boardingDone : Boolean;
        out announced : Boolean;
    }
    action def CloseDoor {
        in announced : Boolean;
        out closed : Boolean;
    }
    action def NotifyClosed {
        in closed : Boolean;
        out confirmation : DoorClosedConfirmation;
    }

    action def ServeStop {
        in speedKmh : Real;
        out confirmation : DoorClosedConfirmation;

        action confirmStop : ConfirmStop;
        action openDoor : OpenDoor;
        action waitBoarding : WaitBoarding;
        action announceClosing : AnnounceClosing;
        action closeDoor : CloseDoor;
        action notifyClosed : NotifyClosed;

        bind confirmStop.speedKmh = speedKmh;
        flow confirmStop.stopped to openDoor.stopped;
        flow openDoor.opened to waitBoarding.opened;
        flow waitBoarding.boardingDone to announceClosing.boardingDone;
        flow announceClosing.announced to closeDoor.announced;
        flow closeDoor.closed to notifyClosed.closed;
        bind notifyClosed.confirmation = confirmation;

        first start;
        then merge m;
        then confirmStop;
        then openDoor;
        then waitBoarding;
        then announceClosing;
        then closeDoor;
        then notifyClosed;
        then done;
    }

    // ---- perform による割り当て ----
    part tramDoorBehaviorContext {
        part doorController : DoorController {
            perform action serveStop : ServeStop;
        }
    }

    // ---- 状態機械 ----
    state def DoorStates {
        in item speed : SpeedSignal;

        attribute speedKmh : Real;

        event occurrence openCommand;
        event occurrence closeCommand;
        event occurrence pinchDetected;
        event occurrence fullyOpened;
        event occurrence fullyClosed;
        event occurrence reopened;

        entry; then closedLocked;

        state closedLocked;
        state opening;
        state opened;
        state closing;
        state reopening; // 障害物検知による再開扉

        // 走行中（速度 > 3 km/h）は開扉しない
        transition closedLocked_to_opening
            first closedLocked
            accept openCommand
            if speedKmh <= 3.0
            then opening;
        transition opening_to_opened
            first opening
            accept fullyOpened
            then opened;
        transition opened_to_closing
            first opened
            accept closeCommand
            then closing;
        transition closing_to_closed
            first closing
            accept fullyClosed
            then closedLocked;
        // 挟み込みを検知したら再開扉
        transition closing_to_reopening
            first closing
            accept pinchDetected
            then reopening;
        transition reopening_to_opened
            first reopening
            accept reopened
            then opened;
    }

    part tramDoorStateContext {
        part doorController : DoorController {
            exhibit state doorStates : DoorStates;
        }
    }
}
