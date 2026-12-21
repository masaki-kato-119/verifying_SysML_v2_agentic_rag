package ParkingBehavior {
    import ScalarValues::*;
    import ParkingDefinitions::*;
    import ParkingStructure::*;

    // ---- アクション定義 ----
    action def AcceptExitRequest {
        in item request : ExitRequest;
        out attribute slotId : Integer;
    }
    action def LocatePallet {
        in attribute slotId : Integer;
        out attribute palletPosition : Real;
    }
    action def TransportPallet {
        in attribute palletPosition : Real;
        out attribute arrived : Boolean;
    }
    action def RotateVehicle {
        in attribute arrived : Boolean;
        out attribute oriented : Boolean;
    }
    action def OpenGateAndConfirm {
        in attribute oriented : Boolean;
        out item vehicle : Vehicle;
    }

    // 車両を出庫する
    action def RetrieveVehicle {
        in item request : ExitRequest;
        out item vehicle : Vehicle;

        action accept : AcceptExitRequest;
        action locate : LocatePallet;
        action transport : TransportPallet;
        action rotate : RotateVehicle;
        action openGate : OpenGateAndConfirm;

        bind accept.request = request;
        flow from accept.slotId to locate.slotId;
        flow from locate.palletPosition to transport.palletPosition;
        flow from transport.arrived to rotate.arrived;
        flow from rotate.oriented to openGate.oriented;
        bind openGate.vehicle = vehicle;

        first start;
        then accept;
        then locate;
        then transport;
        then rotate;
        then openGate;
        then done;
    }

    // ---- perform による割り当て ----
    part def TowerWithBehavior :> ParkingSystem {
        perform action retrieve : RetrieveVehicle;
        perform retrieve.accept by controller;
        perform retrieve.locate by controller;
        perform retrieve.transport by lift;
        perform retrieve.rotate by turntable;
        perform retrieve.openGate by gate;
    }

    // ---- 状態機械 ----
    state def ParkingStates {
        attribute isFull : Boolean;
        attribute personDetected : Boolean;

        item entryRequested : EntryRequest;
        item exitRequested : ExitRequest;
        item personSensed;
        item personCleared;
        item entryDone;
        item exitDone;
        item faultOccurred;
        item repaired;

        entry action initialize;
        entry; then standby;

        state standby;
        state storing;
        state retrieving;
        state suspended;
        state fault;

        // 待機 → 入庫中（満車なら受け付けない）
        transition standbyToStoring
            first standby
            accept entryRequested
            if not isFull
            then storing;
        transition standbyToRetrieving
            first standby
            accept exitRequested
            then retrieving;
        transition storingToStandby
            first storing
            accept entryDone
            then standby;
        transition retrievingToStandby
            first retrieving
            accept exitDone
            then standby;

        // 人の検知による一時停止
        transition storingToSuspended
            first storing
            accept personSensed
            then suspended;
        transition retrievingToSuspended
            first retrieving
            accept personSensed
            then suspended;
        transition suspendedToStandby
            first suspended
            accept personCleared
            then standby;

        // 故障
        transition standbyToFault
            first standby
            accept faultOccurred
            then fault;
        transition storingToFault
            first storing
            accept faultOccurred
            then fault;
        transition retrievingToFault
            first retrieving
            accept faultOccurred
            then fault;
        transition suspendedToFault
            first suspended
            accept faultOccurred
            then fault;
        transition faultToStandby
            first fault
            accept repaired
            then standby;
    }

    part def StatefulTower :> TowerWithBehavior {
        exhibit state operation : ParkingStates;
    }
}
