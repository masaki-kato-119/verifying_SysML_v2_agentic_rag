package EvBehavior {
    private import ScalarValues::*;
    private import EvDefs::*;

    action def Authenticate {
        in item credential : Credential;
        out item authResult : AuthResult;
    }
    action def EstablishCommunication {
        in item authResult : AuthResult;
        out item request : CurrentRequest;
        out item battery : BatteryStatus;
    }
    action def CheckInsulation {
        in item request : CurrentRequest;
        out item approvedRequest : CurrentRequest;
    }
    action def SupplyControlledCurrent {
        in item request : CurrentRequest;
        in item battery : BatteryStatus;
        out item power : DcPower;
        out item billing : BillingData;
    }
    action def Bill {
        in item billing : BillingData;
        out item receipt : Receipt;
    }

    action def ChargeVehicle {
        in item credential : Credential;
        out item power : DcPower;
        out item receipt : Receipt;

        first start;
        then action authenticate : Authenticate {
            in item :>> credential = ChargeVehicle::credential;
        }
        then action communicate : EstablishCommunication;
        then action checkInsulation : CheckInsulation;
        then action supply : SupplyControlledCurrent;
        then action bill : Bill;
        then done;

        flow authenticate.authResult to communicate.authResult;
        flow communicate.request to checkInsulation.request;
        flow checkInsulation.approvedRequest to supply.request;
        flow communicate.battery to supply.battery;
        flow supply.billing to bill.billing;
        bind power = supply.power;
        bind receipt = bill.receipt;
    }

    action chargeSession : ChargeVehicle;

    state def StandStates {
        in attribute stateOfCharge : Real;
        in attribute targetSoc : Real;

        entry; then idle;
        state idle;
        state authenticated;
        state preparing;
        state charging;
        state fault;

        transition authorize first idle accept AuthSucceeded then authenticated;
        transition plugIn first authenticated accept PlugConnected then preparing;
        transition beginCharge first preparing accept InsulationPassed then charging;
        transition prepareFault first preparing accept InsulationFault then fault;
        transition chargeFault first charging accept InsulationFault then fault;
        transition complete first charging if stateOfCharge >= targetSoc then idle;
        transition recover first fault accept FaultReset then idle;
    }
}
