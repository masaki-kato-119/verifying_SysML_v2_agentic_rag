package ParkingBehavior {
    private import ScalarValues::*;
    private import ParkingDefinitions::*;

    item def PalletLocation {
        attribute slotNumber : Natural;
    }
    item def CarriedPallet {
        attribute slotNumber : Natural;
    }

    action def AcceptRetrievalRequest {
        in item request : RetrievalRequest;
        out item acceptedRequest : RetrievalRequest;
    }
    action def LocatePallet {
        in item request : RetrievalRequest;
        out item location : PalletLocation;
    }
    action def TransportPallet {
        in item location : PalletLocation;
        out item pallet : CarriedPallet;
    }
    action def TurnVehicle {
        in item pallet : CarriedPallet;
        out item turnedPallet : CarriedPallet;
    }
    action def OpenGateAndConfirmExit {
        in item pallet : CarriedPallet;
        out item completion : RetrievalCompleted;
    }

    action def RetrieveVehicle {
        in item request : RetrievalRequest;
        out item completion : RetrievalCompleted;

        action acceptRequest : AcceptRetrievalRequest {
            in item request = RetrieveVehicle::request;
            out item acceptedRequest;
        }
        action locatePallet : LocatePallet;
        action transportPallet : TransportPallet;
        action turnVehicle : TurnVehicle;
        action confirmExit : OpenGateAndConfirmExit;

        flow from acceptRequest.acceptedRequest to locatePallet.request;
        flow from locatePallet.location to transportPallet.location;
        flow from transportPallet.pallet to turnVehicle.pallet;
        flow from turnVehicle.turnedPallet to confirmExit.pallet;

        bind completion = confirmExit.completion;

        first start then acceptRequest;
        first acceptRequest then locatePallet;
        first locatePallet then transportPallet;
        first transportPallet then turnVehicle;
        first turnVehicle then confirmExit;
        first confirmExit then done;
    }

    state def ParkingStates {
        attribute isFull : Boolean default false;

        entry; then standby;

        state standby;
        state entering;
        state retrieving;
        state pausedEntering;
        state pausedRetrieving;
        state fault;

        transition standby_to_entering
            first standby
            accept EntryRequest
            if not isFull
            then entering;
        transition standby_to_retrieving
            first standby
            accept RetrievalRequest
            then retrieving;
        transition entering_to_standby
            first entering
            accept EntryCompleted
            then standby;
        transition retrieving_to_standby
            first retrieving
            accept RetrievalCompleted
            then standby;

        transition entering_to_paused
            first entering
            accept PersonDetected
            then pausedEntering;
        transition paused_to_entering
            first pausedEntering
            accept PersonCleared
            then entering;
        transition retrieving_to_paused
            first retrieving
            accept PersonDetected
            then pausedRetrieving;
        transition paused_to_retrieving
            first pausedRetrieving
            accept PersonCleared
            then retrieving;

        transition standby_to_fault
            first standby
            accept FaultOccurred
            then fault;
        transition entering_to_fault
            first entering
            accept FaultOccurred
            then fault;
        transition retrieving_to_fault
            first retrieving
            accept FaultOccurred
            then fault;
        transition pausedEntering_to_fault
            first pausedEntering
            accept FaultOccurred
            then fault;
        transition pausedRetrieving_to_fault
            first pausedRetrieving
            accept FaultOccurred
            then fault;
        transition fault_to_standby
            first fault
            accept FaultReset
            then standby;
    }
}
