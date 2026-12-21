package WaterStructure {
    import WaterDefs::*;
    import WaterBehavior::*;

    part def WaterTreatmentPlant {
        attribute plantCapacity : ScalarValues::Real;       // 処理能力 m3/日
        attribute filtrationRate : ScalarValues::Real;      // ろ過速度 m/日
        attribute chlorineDose : ScalarValues::Real;        // 塩素注入率 mg/L
        attribute reservoirVolume : ScalarValues::Real;     // 浄水池容量 m3
        attribute turbidityLimit : ScalarValues::Real;      // 濁度の上限 度

        part intakePump : IntakePump {
            attribute :>> capacityPerDay = 6000.0;
        }
        part coagulationTank : CoagulationTank {
            attribute :>> capacityPerDay = 6000.0;
        }
        part rapidFilter : RapidFilter {
            attribute :>> filtrationRate = 120.0;
            attribute :>> headLossLimit = 2.5;
        }
        part chlorineInjector : ChlorineInjector {
            attribute :>> injectionRate = 1.0;
        }
        part reservoir : ClearWaterReservoir {
            attribute :>> volume = 2000.0;
        }
        part turbidityMeter : TurbidityMeter {
            attribute :>> turbidityLimit = 0.1;
        }
        part chlorineMeter : ChlorineMeter;
        part monitor : CentralMonitor;

        // 振る舞いの割り当て
        perform action purify : PurifyWater;

        // 内部の接続
        interface pumpToTank : RawWaterInterface connect
            source ::> intakePump.waterOut to target ::> coagulationTank.waterIn;
        interface tankToFilter : RawWaterInterface connect
            source ::> coagulationTank.waterOut to target ::> rapidFilter.waterIn;
        interface turbidityToMonitor : MeasurementInterface connect
            sensor ::> turbidityMeter.measurement to monitor ::> monitor.turbidityIn;
        interface chlorineToMonitor : MeasurementInterface connect
            sensor ::> chlorineMeter.measurement to monitor ::> monitor.chlorineIn;
        interface monitorToPump : CommandInterface connect
            monitor ::> monitor.pumpCommand to device ::> intakePump.command;
        interface monitorToInjector : CommandInterface connect
            monitor ::> monitor.injectorCommand to device ::> chlorineInjector.command;
    }

    part def WaterSystemContext {
        part river : River;
        part plant : WaterTreatmentPlant {
            attribute :>> plantCapacity = 6000.0;
            attribute :>> filtrationRate = 120.0;
            attribute :>> chlorineDose = 1.0;
            attribute :>> reservoirVolume = 2000.0;
            attribute :>> turbidityLimit = 0.1;
        }
        part network : DistributionNetwork;
        part operator : Operator;

        interface riverToPump : RawWaterInterface connect
            source ::> river.rawOut to target ::> plant.intakePump.rawIn;
        interface reservoirToNetwork : TreatedWaterInterface connect
            source ::> plant.reservoir.treatedOut to target ::> network.waterIn;
        interface operatorToMonitor : OperatorInterface connect
            operator ::> operator.consolePort to console ::> plant.monitor.operatorPort;
    }
}
