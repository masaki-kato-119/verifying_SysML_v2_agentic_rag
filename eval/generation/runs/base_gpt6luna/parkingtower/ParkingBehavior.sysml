package ParkingBehavior {
    private import ParkingDefinitions::*;
    private import ParkingStructure::*;

    action def AcceptExitRequest {
        in item request : ExitRequest;
        out item acceptedRequest : ExitRequest;
    }

    action def FindPallet {
        in item request : ExitRequest;
        out item locatedPallet : Pallet;
    }

    action def TransportPallet {
        in item pallet : Pallet;
        out item transportedPallet : Pallet;
    }

    action def TurnVehicle {
        in item pallet : Pallet;
        out item turnedVehicle : Vehicle;
    }

    action def OpenGateAndConfirmExit {
        in item vehicle : Vehicle;
        out item exitedVehicle : Vehicle;
    }

    action def RetrieveVehicle {
        in item request : ExitRequest;
        out item exitedVehicle : Vehicle;

        action acceptRequest : AcceptExitRequest;
        action findPallet : FindPallet;
        action transportPallet : TransportPallet;
        action turnVehicle : TurnVehicle;
        action openGateAndConfirmExit : OpenGateAndConfirmExit;

        flow of ExitRequest from request to acceptRequest.request;
        flow of ExitRequest from acceptRequest.acceptedRequest to findPallet.request;
        flow of Pallet from findPallet.locatedPallet to transportPallet.pallet;
        flow of Pallet from transportPallet.transportedPallet to turnVehicle.pallet;
        flow of Vehicle from turnVehicle.turnedVehicle to openGateAndConfirmExit.vehicle;
        flow of Vehicle from openGateAndConfirmExit.exitedVehicle to exitedVehicle;

        first start then acceptRequest then findPallet then transportPallet
            then turnVehicle then openGateAndConfirmExit then done;
    }

    state def ParkingStateMachine {
        state waiting;
        state entryInProgress;
        state exitInProgress;
        state temporarilyPaused;
        state fault;

        transition startEntry
            first waiting
            accept EntryRequest
            if not isFull
            then entryInProgress;

        transition rejectEntryWhenFull
            first waiting
            accept EntryRequest
            if isFull
            then waiting;

        transition startExit
            first waiting
            accept ExitRequest
            then exitInProgress;

        transition entryComplete
            first entryInProgress
            accept entryCompleted
            then waiting;

        transition exitComplete
            first exitInProgress
            accept exitCompleted
            then waiting;

        transition pauseEntryForPerson
            first entryInProgress
            accept personDetected
            then temporarilyPaused;

        transition pauseExitForPerson
            first exitInProgress
            accept personDetected
            then temporarilyPaused;

        transition resumeEntry
            first temporarilyPaused
            accept areaClear
            if currentOperationIsEntry
            then entryInProgress;

        transition resumeExit
            first temporarilyPaused
            accept areaClear
            if currentOperationIsExit
            then exitInProgress;

        transition failFromWaiting
            first waiting
            accept faultDetected
            then fault;

        transition failFromEntry
            first entryInProgress
            accept faultDetected
            then fault;

        transition failFromExit
            first exitInProgress
            accept faultDetected
            then fault;
    }

    part def ParkingBehaviorOwner {
        perform retrieveVehicle : RetrieveVehicle;
        perform stateMachine : ParkingStateMachine;
    }
}
