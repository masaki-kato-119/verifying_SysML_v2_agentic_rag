package EvStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import EvDefs::*;
    private import EvBehavior::*;

    part def ChargeController {
        attribute targetSoc : Real default 0.8;
        port vehicleComm : ChargeCommPort;
        perform chargeSession.communicate;
    }
    part def PowerConverter {
        attribute maxOutputPower : PowerValue;
        attribute minOutputVoltage : ElectricPotentialDifferenceValue;
        attribute maxOutputVoltage : ElectricPotentialDifferenceValue;
        attribute maxCurrent : ElectricCurrentValue;
        attribute efficiencyPercent : Real;
        port gridIn : ~AcPowerPort;
        port dcOut : DcPowerPort;
        perform chargeSession.supply;
    }
    part def CableConnector {
        attribute cableLength : LengthValue;
        attribute maxCurrent : ElectricCurrentValue;
        port dcIn : ~DcPowerPort;
        port vehicleSide : DcPowerPort;
    }
    part def CoolingUnit {
        attribute coolingCapacity : PowerValue;
    }
    part def InsulationMonitor {
        attribute detectionAndStopTime : DurationValue;
        perform chargeSession.checkInsulation;
    }
    part def PaymentTerminal {
        port server : BillingPort;
        perform chargeSession.authenticate;
        perform chargeSession.bill;
    }
    part def Display;

    part def ChargingStand {
        port gridIn : ~AcPowerPort;
        port dcOut : DcPowerPort;
        port vehicleComm : ChargeCommPort;
        port billingServer : BillingPort;

        part controller : ChargeController;
        part converter : PowerConverter {
            attribute :>> maxOutputPower = 120 [kW];
            attribute :>> minOutputVoltage = 150 [V];
            attribute :>> maxOutputVoltage = 1000 [V];
            attribute :>> maxCurrent = 250 [A];
            attribute :>> efficiencyPercent = 95.0;
        }
        part cable : CableConnector {
            attribute :>> cableLength = 5 [m];
            attribute :>> maxCurrent = 250 [A];
        }
        part cooling : CoolingUnit {
            attribute :>> coolingCapacity = 8 [kW];
        }
        part insulationMonitor : InsulationMonitor {
            attribute :>> detectionAndStopTime = 0.5 [s];
        }
        part terminal : PaymentTerminal;
        part display : Display;

        bind gridIn = converter.gridIn;
        interface internalDc : DcSupplyInterface connect converter.dcOut to cable.dcIn;
        bind dcOut = cable.vehicleSide;
        bind vehicleComm = controller.vehicleComm;
        bind billingServer = terminal.server;

        attribute stateOfCharge : Real default 0.2;

        perform chargeSession;
        exhibit state modes : StandStates {
            in attribute :>> stateOfCharge = ChargingStand::stateOfCharge;
            in attribute :>> targetSoc = controller.targetSoc;
        }
    }

    part def ElectricVehicle {
        attribute batteryCapacity : EnergyValue;
        attribute stateOfCharge : Real;
        port dcIn : ~DcPowerPort;
        port comm : ~ChargeCommPort;
    }
    part def PowerGrid {
        port supply : AcPowerPort;
    }
    part def User;
    part def BillingServer {
        port terminalLink : ~BillingPort;
    }

    part chargingSystem {
        part stand : ChargingStand;
        part vehicle : ElectricVehicle {
            attribute :>> batteryCapacity = 60 [kW*h];
            attribute :>> stateOfCharge = 0.2;
        }
        part grid : PowerGrid;
        part user : User;
        part billingServer : BillingServer;

        interface gridLine : GridInterface connect grid.supply to stand.gridIn;
        interface dcLine : DcSupplyInterface connect stand.dcOut to vehicle.dcIn;
        interface commLine : ChargeCommInterface connect stand.vehicleComm to vehicle.comm;
        interface billingLine : BillingInterface connect stand.billingServer to billingServer.terminalLink;

        attribute chargingTime : DurationValue = ChargingTime(
            vehicle.batteryCapacity,
            vehicle.stateOfCharge,
            stand.controller.targetSoc,
            stand.converter.maxOutputPower);
    }
}
