package DoorBehavior {
    private import DoorDefinitions::*;

    action def ConfirmStop {
        out item stopped : StopConfirmation;
    }
    action def OpenDoor {
        in item stopped : StopConfirmation;
        out item opened : DoorOpened;
    }
    action def WaitForBoarding {
        in item opened : DoorOpened;
        out item completed : BoardingCompleted;
    }
    action def AnnounceClosing {
        in item completed : BoardingCompleted;
        out item notice : ClosingNotice;
    }
    action def CloseDoor {
        in item notice : ClosingNotice;
        out item closed : DoorClosed;
    }
    action def NotifyDoorClosed {
        in item closed : DoorClosed;
        out item confirmation : DoorClosedConfirmation;
    }

    action def ServeStop {
        out item confirmation : DoorClosedConfirmation;

        action confirmStop : ConfirmStop;
        then action openDoor : OpenDoor;
        then action waitForBoarding : WaitForBoarding;
        then action announceClosing : AnnounceClosing;
        then action closeDoor : CloseDoor;
        then action notifyClosed : NotifyDoorClosed;

        flow confirmStop.stopped to openDoor.stopped;
        flow openDoor.opened to waitForBoarding.opened;
        flow waitForBoarding.completed to announceClosing.completed;
        flow announceClosing.notice to closeDoor.notice;
        flow closeDoor.closed to notifyClosed.closed;

        bind confirmation = notifyClosed.confirmation;
    }
}
