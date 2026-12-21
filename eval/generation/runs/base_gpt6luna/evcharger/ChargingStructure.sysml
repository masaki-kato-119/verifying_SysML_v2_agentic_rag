package ChargingStructure {
    import ScalarValues::*;
    import ChargingDomain::*;
    import ChargingBehavior::*;

    part def ChargingStation {
        part controller : ChargingController;
        part converter : PowerConverter {
            attribute :>> maxOutput_kW = 150.0;
            attribute :>> minOutputVoltage_V = 200.0;
            attribute :>> maxOutputVoltage_V = 1000.0;
            attribute :>> maxCurrent_A = 500.0;
            attribute :>> conversionEfficiency_pct = 95.0;
        }
        part cable : ChargingCable {
            attribute :>> length_m = 5.0;
        }
        part cooling : CoolingUnit;
        part insulationMonitor : InsulationMonitor {
            attribute :>> detectionTime_s = 0.5;
        }
        part billingTerminal : BillingTerminal;
        part display : DisplayUnit;

        port vehiclePowerPort : DCSourcePort;
        port vehicleCommPort : ControllerCommPort;
        port paymentPort : PaymentClientPort;

        interface converterToCable : DCChargingInterface
            connect converter.dcPort to cable.dcIn;
        interface cableToStationPort : DCChargingInterface
            connect cable.dcOut to vehiclePowerPort;
        interface controllerToStationPort : VehicleCommunicationInterface
            connect controller.commPort to vehicleCommPort;
        interface terminalToStationPort : PaymentInterface
            connect billingTerminal.paymentPort to paymentPort;

        perform chargeVehicle : ChargeVehicle;
        state lifecycle : ChargerLifecycle;
    }

    part def ChargingSystemContext {
        part station : ChargingStation;
        part vehicle : ElectricVehicle;
        part utility : UtilityGrid;
        part user : User;
        part billingServer : BillingServer;

        interface gridToConverter : GridPowerInterface
            connect utility.gridPort to station.converter.gridPort;
        interface stationToVehiclePower : VehicleDCInterface
            connect station.vehiclePowerPort to vehicle.dcPort;
        interface vehicleToController : VehicleCommunicationInterface
            connect vehicle.commPort to station.vehicleCommPort;
        interface stationToBillingServer : PaymentInterface
            connect station.paymentPort to billingServer.paymentPort;
    }
}
