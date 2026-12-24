package TowerBehavior {
    private import ScalarValues::*;
    private import TowerDefs::*;

    item def PalletLocation;
    item def LoadedPallet;
    item def TurnedVehicle;
    item def ExitConfirmation;

    action def AcceptExitRequest {
        in item request : ExitRequest;
        out item accepted : ExitRequest;
    }
    action def LocatePallet {
        in item request : ExitRequest;
        out item location : PalletLocation;
    }
    action def TransportPallet {
        in item location : PalletLocation;
        out item pallet : LoadedPallet;
    }
    action def TurnVehicle {
        in item pallet : LoadedPallet;
        out item vehicle : TurnedVehicle;
    }
    action def OpenGateAndConfirm {
        in item vehicle : TurnedVehicle;
        out item confirmation : ExitConfirmation;
    }

    action def RetrieveVehicle {
        doc /* 車両を出庫する */
        in item request : ExitRequest;
        out item confirmation : ExitConfirmation;

        first start;
        then action acceptRequest : AcceptExitRequest;
        then action locatePallet : LocatePallet;
        then action transportPallet : TransportPallet;
        then action turnVehicle : TurnVehicle;
        then action openGate : OpenGateAndConfirm;
        then done;

        bind request = acceptRequest.request;
        flow acceptRequest.accepted to locatePallet.request;
        flow locatePallet.location to transportPallet.location;
        flow transportPallet.pallet to turnVehicle.pallet;
        flow turnVehicle.vehicle to openGate.vehicle;
        bind confirmation = openGate.confirmation;
    }

    state def TowerStates {
        in attribute isFull : Boolean;
        in attribute entryInProgress : Boolean;
        in attribute exitInProgress : Boolean;

        entry; then idle;
        state idle;
        state entering;
        state exiting;
        state paused;
        state fault;

        transition startEntry first idle accept EntryRequest if not isFull then entering;
        transition startExit first idle accept ExitRequest then exiting;
        transition finishEntry first entering accept EntryCompleted then idle;
        transition finishExit first exiting accept ExitCompleted then idle;

        transition pauseIdle first idle accept PersonDetected then paused;
        transition pauseEntry first entering accept PersonDetected then paused;
        transition pauseExit first exiting accept PersonDetected then paused;
        transition resumeEntry first paused accept PersonCleared if entryInProgress then entering;
        transition resumeExit first paused accept PersonCleared if exitInProgress then exiting;
        transition resumeIdle first paused accept PersonCleared if not entryInProgress and not exitInProgress then idle;

        transition failIdle first idle accept FaultSignal then fault;
        transition failEntry first entering accept FaultSignal then fault;
        transition failExit first exiting accept FaultSignal then fault;
        transition failPaused first paused accept FaultSignal then fault;
        transition repair first fault accept RepairDone then idle;
    }
}
