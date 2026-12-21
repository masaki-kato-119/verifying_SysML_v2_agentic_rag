package DoorBehavior {
    import ScalarValues::*;

    item def StopConfirmation;
    item def DoorOpenCommand;
    item def BoardingComplete;
    item def ClosingAnnouncement;
    item def DoorCloseCommand;
    item def StopDuration;

    action def ConfirmStopAction {
        out item stopped : StopConfirmation;
    }

    action def OpenDoorAction {
        in item stopConfirmed : StopConfirmation;
        out item doorOpen : DoorOpenCommand;
    }

    action def WaitForBoardingAction {
        in item doorOpen : DoorOpenCommand;
        out item boardingComplete : BoardingComplete;
    }

    action def AnnounceClosingAction {
        in item boardingComplete : BoardingComplete;
        out item closingAnnounced : ClosingAnnouncement;
    }

    action def CloseDoorAction {
        in item closingAnnounced : ClosingAnnouncement;
        out item doorClosed : DoorCloseCommand;
    }

    action def NotifyDoorClosedAction {
        in item doorClosed : DoorCloseCommand;
        out item confirmationSent : Boolean;
    }

    action def StopForBoardingAction {
        in attribute passengerCount : Real;
        in attribute secondsPerPassenger : Real;
        in attribute doorCount : Real;
        out attribute estimatedStopTime_s : Real;

        action confirmStop : ConfirmStopAction;
        action openDoor : OpenDoorAction;
        action waitForBoarding : WaitForBoardingAction;
        action announceClosing : AnnounceClosingAction;
        action closeDoor : CloseDoorAction;
        action notifyDoorClosed : NotifyDoorClosedAction;

        first confirmStop then openDoor;
        then waitForBoarding;
        then announceClosing;
        then closeDoor;
        then notifyDoorClosed;

        flow of StopConfirmation from confirmStop.stopped to openDoor.stopConfirmed;
        flow of DoorOpenCommand from openDoor.doorOpen to waitForBoarding.doorOpen;
        flow of BoardingComplete from waitForBoarding.boardingComplete to announceClosing.boardingComplete;
        flow of ClosingAnnouncement from announceClosing.closingAnnounced to closeDoor.closingAnnounced;
        flow of DoorCloseCommand from closeDoor.doorClosed to notifyDoorClosed.doorClosed;
    }
}
