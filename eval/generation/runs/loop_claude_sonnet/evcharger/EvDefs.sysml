package EvDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def AcPower;
    item def DcPower;
    item def CurrentRequest {
        attribute requestedCurrent : ElectricCurrentValue;
    }
    item def BatteryStatus {
        attribute stateOfCharge : Real;
    }
    item def ChargeControlInfo;
    item def Credential;
    item def AuthRequest;
    item def AuthResult;
    item def BillingData;
    item def Receipt;

    item def AuthSucceeded;
    item def PlugConnected;
    item def InsulationPassed;
    item def InsulationFault;
    item def FaultReset;

    port def AcPowerPort {
        out item power : AcPower;
    }
    port def DcPowerPort {
        out item power : DcPower;
    }
    port def ChargeCommPort {
        in item request : CurrentRequest;
        in item battery : BatteryStatus;
        out item info : ChargeControlInfo;
    }
    port def BillingPort {
        out item auth : AuthRequest;
        out item billing : BillingData;
        in item authResult : AuthResult;
    }

    interface def GridInterface {
        end source : AcPowerPort;
        end sink : ~AcPowerPort;
        flow source.power to sink.power;
    }
    interface def DcSupplyInterface {
        end source : DcPowerPort;
        end sink : ~DcPowerPort;
        flow source.power to sink.power;
    }
    interface def ChargeCommInterface {
        end charger : ChargeCommPort;
        end vehicle : ~ChargeCommPort;
        flow vehicle.request to charger.request;
        flow vehicle.battery to charger.battery;
        flow charger.info to vehicle.info;
    }
    interface def BillingInterface {
        end terminal : BillingPort;
        end server : ~BillingPort;
        flow terminal.auth to server.auth;
        flow terminal.billing to server.billing;
        flow server.authResult to terminal.authResult;
    }

    calc def ChargingTime {
        in batteryCapacity : EnergyValue;
        in currentSoc : Real;
        in targetSoc : Real;
        in chargingPower : PowerValue;
        return : DurationValue = batteryCapacity * (targetSoc - currentSoc) / chargingPower;
    }
}
