package WaterStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import WaterDefs::*;
    private import WaterBehavior::*;

    part def IntakePump {
        port inlet : ~WaterPort;
        port outlet : WaterPort;
        port control : ~CommandPort;
    }
    part def CoagulationBasin {
        port inlet : ~WaterPort;
        port outlet : WaterPort;
    }
    part def RapidFilter {
        attribute filtrationRate : SpeedValue default 120 [m/day];
        attribute headLoss : LengthValue default 0.5 [m];
        port inlet : ~WaterPort;
        port outlet : WaterPort;
    }
    part def ChlorineInjector {
        attribute injectionRate : MassConcentrationValue default 1.0 [g/m^3];
        port inlet : ~WaterPort;
        port outlet : WaterPort;
        port control : ~CommandPort;
    }
    part def ClearWaterReservoir {
        attribute capacity : VolumeValue default 2000 [m^3];
        port inlet : ~WaterPort;
        port outlet : WaterPort;
    }
    part def Turbidimeter {
        attribute turbidity : Real default 0.05;
        port output : MeasurePort;
    }
    part def ChlorineMeter {
        attribute residualChlorine : MassConcentrationValue default 0.4 [g/m^3];
        port output : MeasurePort;
    }
    part def MonitoringPanel {
        port rawTurbidityInput : ~MeasurePort;
        port treatedTurbidityInput : ~MeasurePort;
        port chlorineInput : ~MeasurePort;
        port pumpCommand : CommandPort;
        port injectorCommand : CommandPort;
        port operation : OperationPort;
    }

    part def River {
        port rawWater : WaterPort;
    }
    part def DistributionNetwork {
        port supplyInlet : ~WaterPort;
    }
    part def Operator {
        port console : ~OperationPort;
    }

    part def WaterPlant {
        attribute capacity : VolumeFlowRateValue default 6000 [m^3/day];
        attribute turbidityLimit : Real default 0.1;
        attribute requiredFilterArea : AreaValue = FilterArea(capacity, rapidFilter.filtrationRate);

        port rawWaterInlet : ~WaterPort;
        port supplyOutlet : WaterPort;
        port operatorConsole : OperationPort;

        perform action purify : PurifyRawWater;

        part intakePump : IntakePump {
            perform purify.takeIn;
        }
        part basin : CoagulationBasin {
            perform purify.coagulate;
        }
        part rapidFilter : RapidFilter {
            perform purify.filtrate;
        }
        part injector : ChlorineInjector {
            perform purify.disinfect;
        }
        part reservoir : ClearWaterReservoir {
            perform purify.checkAndDeliver;
        }
        part rawTurbidimeter : Turbidimeter {
            attribute :>> turbidity = 3.0;
        }
        part treatedTurbidimeter : Turbidimeter;
        part chlorineMeter : ChlorineMeter;
        part panel : MonitoringPanel;

        bind rawWaterInlet = intakePump.inlet;
        bind supplyOutlet = reservoir.outlet;
        bind operatorConsole = panel.operation;

        interface pumpToBasin : WaterInterface connect intakePump.outlet to basin.inlet;
        interface basinToFilter : WaterInterface connect basin.outlet to rapidFilter.inlet;
        interface filterToInjector : WaterInterface connect rapidFilter.outlet to injector.inlet;
        interface injectorToReservoir : WaterInterface connect injector.outlet to reservoir.inlet;

        interface rawTurbidityLine : MeasureInterface connect rawTurbidimeter.output to panel.rawTurbidityInput;
        interface treatedTurbidityLine : MeasureInterface connect treatedTurbidimeter.output to panel.treatedTurbidityInput;
        interface chlorineLine : MeasureInterface connect chlorineMeter.output to panel.chlorineInput;

        interface pumpControl : CommandInterface connect panel.pumpCommand to intakePump.control;
        interface injectorControl : CommandInterface connect panel.injectorCommand to injector.control;

        exhibit state modes : PlantStates {
            in attribute :>> headLoss = rapidFilter.headLoss;
            in attribute :>> rawTurbidity = rawTurbidimeter.turbidity;
        }
    }

    part waterSupply {
        part river : River;
        part plant : WaterPlant;
        part network : DistributionNetwork;
        part operator : Operator;

        interface intakeLine : WaterInterface connect river.rawWater to plant.rawWaterInlet;
        interface distributionLine : WaterInterface connect plant.supplyOutlet to network.supplyInlet;
        interface operationLine : OperationInterface connect plant.operatorConsole to operator.console;
    }
}
