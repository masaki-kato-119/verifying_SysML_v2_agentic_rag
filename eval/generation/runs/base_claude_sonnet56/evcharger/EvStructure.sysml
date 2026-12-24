package EvStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import EvDefinitions::*;
    private import EvBehavior::*;
    private import EvCalculations::*;

    part def ChargeController {
        port vehicleComm : ChargingCommPort;
    }
    part def PowerConverter {
        attribute maxOutputPower : PowerValue;
        attribute minOutputVoltage : ElectricPotentialDifferenceValue;
        attribute maxOutputVoltage : ElectricPotentialDifferenceValue;
        attribute maxCurrent : ElectricCurrentValue;
        attribute conversionEfficiencyPercent : Real;
        port acIn : ~AcPowerPort;
        port dcOut : DcPowerPort;
    }
    part def Connector;
    part def ChargingCable {
        attribute cableLength : LengthValue;
        port dcIn : ~DcPowerPort;
        port dcOut : DcPowerPort;
        part connector : Connector;
    }
    part def CoolingUnit;
    part def InsulationMonitor {
        attribute detectAndStopTime : DurationValue;
    }
    part def BillingTerminal {
        port billing : BillingPort;
    }
    part def Display;

    part def ChargingStation {
        attribute currentSocPercent : Real;
        attribute targetSocPercent : Real default 80.0;

        perform action chargeVehicle : ChargeVehicle;

        exhibit state stationState : StationStates {
            :>> socNow = currentSocPercent;
            :>> socGoal = targetSocPercent;
        }

        part controller : ChargeController {
            perform chargeVehicle.establishCommunication;
        }
        part converter : PowerConverter {
            perform chargeVehicle.supplyPower;
        }
        part cable : ChargingCable;
        part cooling : CoolingUnit;
        part insulationMonitor : InsulationMonitor {
            perform chargeVehicle.checkInsulation;
        }
        part billingTerminal : BillingTerminal {
            perform chargeVehicle.authenticate;
            perform chargeVehicle.bill;
        }
        part display : Display;

        interface converterToCable : DcSupplyInterface
            connect supplier ::> converter.dcOut to receiver ::> cable.dcIn;
    }

    part def ElectricVehicle {
        attribute batteryCapacity : EnergyValue;
        port dcIn : ~DcPowerPort;
        port comm : ~ChargingCommPort;
    }
    part def PowerGrid {
        port acOut : AcPowerPort;
    }
    part def User;
    part def BillingServer {
        port billing : ~BillingPort;
    }

    part def ChargingSystem {
        part station : ChargingStation;
        part vehicle : ElectricVehicle;
        part grid : PowerGrid;
        part user : User;
        part billingServer : BillingServer;

        interface gridSupply : GridSupplyInterface
            connect supplier ::> grid.acOut to receiver ::> station.converter.acIn;
        interface vehicleSupply : DcSupplyInterface
            connect supplier ::> station.cable.dcOut to receiver ::> vehicle.dcIn;
        interface chargingComm : ChargingCommInterface
            connect charger ::> station.controller.vehicleComm to vehicle ::> vehicle.comm;
        interface billingLink : BillingInterface
            connect terminal ::> station.billingTerminal.billing to server ::> billingServer.billing;
    }

    part evChargingSystem : ChargingSystem {
        part :>> station {
            part :>> converter {
                attribute :>> maxOutputPower = 150000.0 [W];
                attribute :>> minOutputVoltage = 150.0 [V];
                attribute :>> maxOutputVoltage = 1000.0 [V];
                attribute :>> maxCurrent = 350.0 [A];
                attribute :>> conversionEfficiencyPercent = 95.0;
            }
            part :>> cable {
                attribute :>> cableLength = 5.0 [m];
            }
            part :>> insulationMonitor {
                attribute :>> detectAndStopTime = 0.5 [s];
            }
        }
        part :>> vehicle {
            attribute :>> batteryCapacity = 216000000.0 [J];
        }
        attribute estimatedChargingTime : DurationValue =
            ChargingTime(vehicle.batteryCapacity, 20.0, 80.0, station.converter.maxOutputPower);
    }
}
