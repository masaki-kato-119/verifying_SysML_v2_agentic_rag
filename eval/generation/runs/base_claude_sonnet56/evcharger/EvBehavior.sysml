package EvBehavior {
    private import ScalarValues::*;
    private import EvDefinitions::*;

    action def AuthenticateUser {
        in item credential : UserCredential;
        out item authResult : AuthResult;
    }
    action def EstablishCommunication {
        in item authResult : AuthResult;
        out item session : ChargingSession;
        out item batteryStatus : BatteryStatus;
    }
    action def CheckInsulation {
        in item session : ChargingSession;
        out item insulationResult : InsulationResult;
    }
    action def SupplyControlledPower {
        in item insulationResult : InsulationResult;
        in item batteryStatus : BatteryStatus;
        out item chargeResult : ChargeResult;
    }
    action def BillCharge {
        in item chargeResult : ChargeResult;
        out item billingRecord : BillingRecord;
    }

    action def ChargeVehicle {
        in item userCredential : UserCredential;
        out item receipt : BillingRecord;

        first start;
        then action authenticate : AuthenticateUser {
            in item credential = userCredential;
            out item authResult;
        }
        then action establishCommunication : EstablishCommunication;
        then action checkInsulation : CheckInsulation;
        then action supplyPower : SupplyControlledPower;
        then action bill : BillCharge;
        then done;

        flow authenticate.authResult to establishCommunication.authResult;
        flow establishCommunication.session to checkInsulation.session;
        flow checkInsulation.insulationResult to supplyPower.insulationResult;
        flow establishCommunication.batteryStatus to supplyPower.batteryStatus;
        flow supplyPower.chargeResult to bill.chargeResult;

        bind receipt = bill.billingRecord;
    }

    attribute def UserAuthenticated;
    attribute def CommunicationEstablished;
    attribute def InsulationConfirmed;
    attribute def InsulationFault;
    attribute def FaultCleared;

    state def StationStates {
        attribute socNow : Real;
        attribute socGoal : Real;

        entry; then standby;

        state standby;
        state authenticated;
        state preparing;
        state charging;
        state fault;

        transition standbyToAuthenticated
            first standby
            accept UserAuthenticated
            then authenticated;
        transition authenticatedToPreparing
            first authenticated
            accept CommunicationEstablished
            then preparing;
        transition preparingToCharging
            first preparing
            accept InsulationConfirmed
            then charging;
        transition preparingToFault
            first preparing
            accept InsulationFault
            then fault;
        transition chargingToFault
            first charging
            accept InsulationFault
            then fault;
        transition chargingToStandby
            first charging
            accept when socNow >= socGoal
            then standby;
        transition faultToStandby
            first fault
            accept FaultCleared
            then standby;
    }
}
