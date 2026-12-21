package Behavior {
    import Definitions::*;
    import ScalarValues::*;

    // ---- アクション ----
    action def AuthenticateUser {
        in item credential : AuthRequest;
        out item session : SessionToken;
    }
    action def EstablishCommunication {
        in item session : SessionToken;
        in item vehicleRequest : ChargeRequest;
        out item request : ChargeRequest;
    }
    action def CheckInsulation {
        in item request : ChargeRequest;
        out item request2 : ChargeRequest;
    }
    action def ControlCurrentSupply {
        in item request : ChargeRequest;
        out item delivered : EnergyKWh;
    }
    action def BillCustomer {
        in item delivered : EnergyKWh;
        out item bill : BillingRecord;
    }

    action def ChargeVehicle {
        in item credential : AuthRequest;
        in item vehicleRequest : ChargeRequest;
        out item bill : BillingRecord;

        first start;
        then action authenticate : AuthenticateUser;
        then action establish : EstablishCommunication;
        then action checkInsulation : CheckInsulation;
        then action supply : ControlCurrentSupply;
        then action billing : BillCustomer;
        then done;

        bind authenticate.credential = credential;
        bind establish.vehicleRequest = vehicleRequest;
        bind bill = billing.bill;

        flow authenticate.session to establish.session;
        flow establish.request to checkInsulation.request;
        flow checkInsulation.request2 to supply.request;
        flow supply.delivered to billing.delivered;
    }

    // ---- 状態機械 ----
    state def StationStates {
        entry; then standby;

        state standby;
        state authenticated;
        state preparing;
        state charging;
        state fault;

        transition standbyToAuthenticated
            first standby
            accept AuthSucceeded
            then authenticated;
        transition authenticatedToPreparing
            first authenticated
            accept VehicleConnected
            then preparing;
        transition preparingToCharging
            first preparing
            accept InsulationOk
            then charging;
        transition chargingToStandby
            first charging
            accept TargetSocReached
            then standby;
        transition authenticatedToFault
            first authenticated
            accept InsulationFault
            then fault;
        transition preparingToFault
            first preparing
            accept InsulationFault
            then fault;
        transition chargingToFault
            first charging
            accept InsulationFault
            then fault;
        transition faultToStandby
            first fault
            accept FaultCleared
            then standby;
    }

    // ---- 計算 ----
    calc def ChargeTimeHours {
        in batteryCapacityKWh : EnergyKWh;
        in currentSocPercent : PercentValue;
        in targetSocPercent : PercentValue;
        in outputPowerKW : PowerKW;
        return chargeTime : TimeHours =
            batteryCapacityKWh * (targetSocPercent - currentSocPercent) / 100 / outputPowerKW;
    }
}
