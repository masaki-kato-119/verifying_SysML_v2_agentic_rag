package EvDefinitions {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def AcPower {
        attribute voltage : ElectricPotentialDifferenceValue;
        attribute current : ElectricCurrentValue;
    }
    item def DcPower {
        attribute voltage : ElectricPotentialDifferenceValue;
        attribute current : ElectricCurrentValue;
    }
    item def CurrentRequest {
        attribute requestedCurrent : ElectricCurrentValue;
    }
    item def BatteryStatus {
        attribute stateOfCharge : Real;
        attribute batteryCapacity : EnergyValue;
        attribute batteryVoltage : ElectricPotentialDifferenceValue;
    }
    item def ChargerStatus {
        attribute availableCurrent : ElectricCurrentValue;
    }
    item def UserCredential;
    item def AuthRequest;
    item def AuthResult {
        attribute accepted : Boolean;
    }
    item def ChargingSession;
    item def InsulationResult {
        attribute insulationOk : Boolean;
    }
    item def ChargeResult {
        attribute deliveredEnergy : EnergyValue;
    }
    item def BillingRecord {
        attribute amountYen : Real;
    }

    port def AcPowerPort {
        out item power : AcPower;
    }
    port def DcPowerPort {
        out item power : DcPower;
    }
    port def ChargingCommPort {
        in item currentRequest : CurrentRequest;
        in item batteryStatus : BatteryStatus;
        out item chargerStatus : ChargerStatus;
    }
    port def BillingPort {
        out item authRequest : AuthRequest;
        in item authResult : AuthResult;
        out item billingRecord : BillingRecord;
    }

    interface def GridSupplyInterface {
        end supplier : AcPowerPort;
        end receiver : ~AcPowerPort;
        flow supplier.power to receiver.power;
    }
    interface def DcSupplyInterface {
        end supplier : DcPowerPort;
        end receiver : ~DcPowerPort;
        flow supplier.power to receiver.power;
    }
    interface def ChargingCommInterface {
        end charger : ChargingCommPort;
        end vehicle : ~ChargingCommPort;
        flow vehicle.currentRequest to charger.currentRequest;
        flow vehicle.batteryStatus to charger.batteryStatus;
        flow charger.chargerStatus to vehicle.chargerStatus;
    }
    interface def BillingInterface {
        end terminal : BillingPort;
        end server : ~BillingPort;
        flow terminal.authRequest to server.authRequest;
        flow server.authResult to terminal.authResult;
        flow terminal.billingRecord to server.billingRecord;
    }
}
