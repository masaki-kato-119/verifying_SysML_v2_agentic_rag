package HairdryerStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // 信号・給電の型
    item def Electricity;
    attribute def OverheatSignal {
        attribute overheated : Boolean;
    }

    // ポート定義
    port def PowerOutPort {
        out item electricity : Electricity;
    }
    port def PowerInPort {
        in item electricity : Electricity;
    }
    port def OverheatSensePort {
        out attribute signal : OverheatSignal;
    }
    port def OverheatInPort {
        in attribute signal : OverheatSignal;
    }

    // インタフェース定義
    interface def PowerSupplyInterface {
        end supplier : PowerOutPort;
        end consumer : PowerInPort;
    }
    interface def OverheatDetectionInterface {
        end sensor : OverheatSensePort;
        end heater : OverheatInPort;
    }

    // 部品定義
    part def FanMotor;
    part def Heater {
        attribute heaterPower : PowerValue;
        port overheatIn : OverheatInPort;
    }
    part def ThermalFuse;
    part def TemperatureSensor {
        port overheatOut : OverheatSensePort;
    }
    part def SelectorSwitch;

    part def HairdryerBody {
        attribute heaterPower : PowerValue;
        attribute airflow : VolumetricFlowRateValue;
        attribute outletTemperature : ThermodynamicTemperatureValue;

        port powerIn : PowerInPort;

        part fanMotor : FanMotor;
        part heater : Heater;
        part thermalFuse : ThermalFuse;
        part temperatureSensor : TemperatureSensor;
        part selectorSwitch : SelectorSwitch;

        interface overheatLink : OverheatDetectionInterface connect
            sensor ::> temperatureSensor.overheatOut to
            heater ::> heater.overheatIn;
    }

    part def WallOutlet {
        port powerOut : PowerOutPort;
    }

    part def Hairdryer {
        part body : HairdryerBody;
    }

    // 全体構成
    part hairdryerSystem {
        part outlet : WallOutlet;
        part dryer : Hairdryer;

        interface powerLink : PowerSupplyInterface connect
            supplier ::> outlet.powerOut to
            consumer ::> dryer.body.powerIn;
    }
}
