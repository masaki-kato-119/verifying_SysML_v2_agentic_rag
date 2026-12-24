package WaterPlantStructure {
    private import ScalarValues::*;
    private import WaterPlantDefinitions::*;
    private import WaterPlantBehavior::*;
    private import WaterPlantCalculations::*;

    part def IntakePump {
        port rawWaterIn : ~RawWaterPort;
        port commandIn : ~CommandPort;
    }
    part def CoagulationSedimentationTank;
    part def RapidSandFilter {
        attribute filtrationRate : Real default 120.0; // m/日
        attribute headLoss : Real;                     // m
        attribute headLossLimit : Real default 2.0;    // m
        attribute filtrationArea : Real;               // m^2
    }
    part def ChlorineInjector {
        attribute injectionRate : Real default 1.0; // mg/L
        port commandIn : ~CommandPort;
    }
    part def ClearWaterReservoir {
        attribute volume : Real default 1000.0; // m^3
        port supplyOut : CleanWaterPort;
    }
    part def TurbidityMeter {
        port measurementOut : MeasurementPort;
    }
    part def ResidualChlorineMeter {
        port measurementOut : MeasurementPort;
    }
    part def CentralMonitoringPanel {
        port turbidityIn : ~MeasurementPort;
        port chlorineIn : ~MeasurementPort;
        port pumpCommandOut : CommandPort;
        port injectorCommandOut : CommandPort;
        port operation : OperationPort;
    }

    part def River {
        port rawWaterOut : RawWaterPort;
    }
    part def DistributionNetwork {
        port supplyIn : ~CleanWaterPort;
    }
    part def Operator {
        port operation : ~OperationPort;
    }

    part def WaterPlant {
        attribute capacity : Real default 6000.0;           // m^3/日
        attribute treatedTurbidity : Real default 0.05;     // 度
        attribute residualChlorine : Real default 0.4;      // mg/L
        attribute turbidityLimit : Real default 0.1;        // 度(浄水の上限)
        attribute rawTurbidity : Real;                      // 度
        attribute rawTurbidityLimit : Real default 10.0;    // 度(高濁度運転の判定値)

        port rawWaterIn : ~RawWaterPort;
        port supplyOut : CleanWaterPort;
        port operation : OperationPort;

        part intakePump : IntakePump {
            perform purify.intake;
        }
        part sedimentationTank : CoagulationSedimentationTank {
            perform purify.coagulate;
        }
        part rapidFilter : RapidSandFilter {
            perform purify.filtration;
            attribute :>> filtrationArea = RequiredFiltrationArea(WaterPlant::capacity, filtrationRate);
        }
        part chlorineInjector : ChlorineInjector {
            perform purify.disinfect;
        }
        part reservoir : ClearWaterReservoir {
            perform purify.deliver;
        }
        part turbidityMeter : TurbidityMeter;
        part chlorineMeter : ResidualChlorineMeter;
        part monitoringPanel : CentralMonitoringPanel;

        perform action purify : PurifyRawWater;

        exhibit state operationState : OperationStates {
            in attribute headLoss = rapidFilter.headLoss;
            in attribute headLossLimit = rapidFilter.headLossLimit;
            in attribute rawTurbidity = WaterPlant::rawTurbidity;
            in attribute rawTurbidityLimit = WaterPlant::rawTurbidityLimit;
        }

        bind rawWaterIn = intakePump.rawWaterIn;
        bind supplyOut = reservoir.supplyOut;
        bind operation = monitoringPanel.operation;

        interface turbidityLink : MeasurementInterface
            connect turbidityMeter.measurementOut to monitoringPanel.turbidityIn;
        interface chlorineLink : MeasurementInterface
            connect chlorineMeter.measurementOut to monitoringPanel.chlorineIn;
        interface pumpCommandLink : CommandInterface
            connect monitoringPanel.pumpCommandOut to intakePump.commandIn;
        interface injectorCommandLink : CommandInterface
            connect monitoringPanel.injectorCommandOut to chlorineInjector.commandIn;
    }

    part def WaterSupplyContext {
        part river : River;
        part plant : WaterPlant;
        part distributionNetwork : DistributionNetwork;
        part plantOperator : Operator;

        interface rawWaterLink : RawWaterInterface
            connect river.rawWaterOut to plant.rawWaterIn;
        interface supplyLink : WaterSupplyInterface
            connect plant.supplyOut to distributionNetwork.supplyIn;
        interface operationLink : OperationInterface
            connect plant.operation to plantOperator.operation;
    }

    part waterSupply : WaterSupplyContext;
}
