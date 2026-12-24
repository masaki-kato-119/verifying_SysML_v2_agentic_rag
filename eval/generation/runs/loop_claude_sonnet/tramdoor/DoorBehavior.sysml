package DoorBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import DoorDefs::*;

    action def ConfirmStop {
        in attribute speed : SpeedValue;
        out attribute stopped : Boolean;
    }
    action def OpenDoor {
        in attribute stopped : Boolean;
        in item permission : OpenPermission;
        out attribute opened : Boolean;
    }
    action def WaitForBoarding {
        in attribute opened : Boolean;
        out attribute boardingDone : Boolean;
    }
    action def AnnounceClosing {
        in attribute boardingDone : Boolean;
        out item announcement : Announcement;
        out attribute announced : Boolean;
    }
    action def CloseDoor {
        in attribute announced : Boolean;
        in item permission : ClosePermission;
        out attribute closed : Boolean;
    }
    action def NotifyClosed {
        in attribute closed : Boolean;
        out item confirmation : DoorClosedConfirm;
    }

    action def ServeStop {
        in attribute speed : SpeedValue;
        in item openPermission : OpenPermission;
        in item closePermission : ClosePermission;
        out item announcement : Announcement;
        out item confirmation : DoorClosedConfirm;

        first start;
        then action confirmStop : ConfirmStop;
        then action openDoor : OpenDoor;
        then action waitForBoarding : WaitForBoarding;
        then action announceClosing : AnnounceClosing;
        then action closeDoor : CloseDoor;
        then action notifyClosed : NotifyClosed;
        then done;

        bind speed = confirmStop.speed;
        bind openPermission = openDoor.permission;
        flow confirmStop.stopped to openDoor.stopped;
        flow openDoor.opened to waitForBoarding.opened;
        flow waitForBoarding.boardingDone to announceClosing.boardingDone;
        flow announceClosing.announced to closeDoor.announced;
        bind closePermission = closeDoor.permission;
        flow closeDoor.closed to notifyClosed.closed;
        bind announcement = announceClosing.announcement;
        bind confirmation = notifyClosed.confirmation;
    }

    state def DoorStates {
        in attribute speed : SpeedValue;
        in attribute openPermitted : Boolean;
        attribute inhibitSpeed : SpeedValue default 3 ['km/h'];

        entry; then closedLocked;
        state closedLocked;
        state opening;
        state opened;
        state closing;
        state reopening;

        transition openByDriver first closedLocked accept OpenPermission if speed <= inhibitSpeed then opening;
        transition openByButton first closedLocked accept OpenRequest if openPermitted and speed <= inhibitSpeed then opening;
        transition openingDone first opening accept FullyOpened then opened;
        transition startClosing first opened accept ClosePermission then closing;
        transition pinch first closing accept PinchDetected then reopening;
        transition reopened first reopening accept FullyOpened then opened;
        transition closingDone first closing accept FullyClosed then closedLocked;
    }
}
