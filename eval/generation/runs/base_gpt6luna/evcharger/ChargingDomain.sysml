package ChargingDomain {
    import ScalarValues::*;

    item def ElectricalPower {
        attribute voltage_V : Real;
        attribute current_A : Real;
    }

    item def VehicleChargeStatus {
        attribute requestedCurrent_A : Real;
        attribute batterySOC_pct : Real;
    }

    item def CurrentCommand {
        attribute current_A : Real;
    }

    item def UserIdentity {
        attribute userId : String;
        attribute credential : String;
    }

    item def AuthenticationRequest {
        attribute userId : String;
        attribute credential : String;
    }

    item def AuthenticationResult {
        attribute accepted : Boolean;
        attribute sessionId : String;
    }

    item def BillingRecord {
        attribute sessionId : String;
        attribute energy_kWh : Real;
        attribute amount : Real;
    }

    item def BillingAcknowledgement {
        attribute accepted : Boolean;
        attribute transactionId : String;
    }

    port def GridSourcePort {
        out item power : ElectricalPower;
    }

    port def ConverterGridPort {
        in item power : ElectricalPower;
    }

    port def DCSourcePort {
        out item power : ElectricalPower;
    }

    port def DCInputPort {
        in item power : ElectricalPower;
    }

    port def VehicleDCInputPort {
        in item power : ElectricalPower;
    }

    port def VehicleCommPort {
        out item chargeStatus : VehicleChargeStatus;
        in item currentCommand : CurrentCommand;
    }

    port def ControllerCommPort {
        in item chargeStatus : VehicleChargeStatus;
        out item currentCommand : CurrentCommand;
    }

    port def PaymentClientPort {
        out item authenticationRequest : AuthenticationRequest;
        in item authenticationResult : AuthenticationResult;
        out item billingRecord : BillingRecord;
        in item billingAcknowledgement : BillingAcknowledgement;
    }

    port def PaymentServerPort {
        in item authenticationRequest : AuthenticationRequest;
        out item authenticationResult : AuthenticationResult;
        in item billingRecord : BillingRecord;
        out item billingAcknowledgement : BillingAcknowledgement;
    }

    interface def GridPowerInterface {
        end source : GridSourcePort;
        end sink : ConverterGridPort;
    }

    interface def DCChargingInterface {
        end source : DCSourcePort;
        end sink : DCInputPort;
    }

    interface def VehicleDCInterface {
        end source : DCSourcePort;
        end sink : VehicleDCInputPort;
    }

    interface def VehicleCommunicationInterface {
        end vehicle : VehicleCommPort;
        end controller : ControllerCommPort;
    }

    interface def PaymentInterface {
        end client : PaymentClientPort;
        end server : PaymentServerPort;
    }

    part def UtilityGrid {
        port gridPort : GridSourcePort;
    }

    part def ElectricVehicle {
        port dcPort : VehicleDCInputPort;
        port commPort : VehicleCommPort;
        attribute batteryCapacity_kWh : Real;
        attribute currentSOC_pct : Real;
    }

    part def User {
        attribute userId : String;
    }

    part def BillingServer {
        port paymentPort : PaymentServerPort;
    }

    part def ChargingController {
        port commPort : ControllerCommPort;
    }

    part def PowerConverter {
        port gridPort : ConverterGridPort;
        port dcPort : DCSourcePort;
        attribute maxOutput_kW : Real;
        attribute minOutputVoltage_V : Real;
        attribute maxOutputVoltage_V : Real;
        attribute maxCurrent_A : Real;
        attribute conversionEfficiency_pct : Real;
    }

    part def ChargingCable {
        port dcIn : DCInputPort;
        port dcOut : DCSourcePort;
        part connector : DCConnector;
        attribute length_m : Real;
    }

    part def DCConnector;

    part def CoolingUnit;

    part def InsulationMonitor {
        attribute detectionTime_s : Real;
    }

    part def BillingTerminal {
        port paymentPort : PaymentClientPort;
    }

    part def DisplayUnit;
}
