package KettleStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 流れる品目 ----
    item def ElectricPower;
    item def TemperatureReading;

    // ---- ポート定義 ----
    port def PowerOutPort {
        out item power : ElectricPower;
    }
    port def PowerInPort {
        in item power : ElectricPower;
    }
    port def MeasurementOutPort {
        out item reading : TemperatureReading;
    }
    port def MeasurementInPort {
        in item reading : TemperatureReading;
    }

    // ---- インタフェース定義 ----
    interface def PowerSupplyInterface {
        end supplier : PowerOutPort;
        end consumer : PowerInPort;
    }
    interface def MeasurementInterface {
        end source : MeasurementOutPort;
        end sink : MeasurementInPort;
    }

    // ---- 部品定義 ----
    part def PowerBase {
        port powerOut : PowerOutPort;
    }

    part def Body {
        attribute capacity : VolumeValue;
        port powerIn : PowerInPort;
    }

    part def Heater {
        attribute heaterPower : PowerValue;
    }

    part def TemperatureSensor {
        port measurementOut : MeasurementOutPort;
    }

    part def Controller {
        attribute boilingThreshold : ThermodynamicTemperatureValue;
        port measurementIn : MeasurementInPort;
    }

    part def PowerSwitch;

    part def Kettle {
        attribute capacity : VolumeValue = 1.0 [L];
        attribute heaterPower : PowerValue = 1200 [W];
        attribute boilingThreshold : ThermodynamicTemperatureValue = 100 [SI::'°C'];

        part body : Body {
            attribute :>> capacity = Kettle::capacity;
            port :>> powerIn;
        }
        part heater : Heater {
            attribute :>> heaterPower = Kettle::heaterPower;
        }
        part sensor : TemperatureSensor {
            port :>> measurementOut;
        }
        part controller : Controller {
            attribute :>> boilingThreshold = Kettle::boilingThreshold;
            port :>> measurementIn;
        }
        part powerSwitch : PowerSwitch;

        // 温度センサー -> 制御器の計測値
        interface measurementLink : MeasurementInterface connect
            source ::> sensor.measurementOut to sink ::> controller.measurementIn;
    }

    // 外部の電源ベースとケトルの組み合わせ
    part def KettleSystem {
        part powerBase : PowerBase;
        part kettle : Kettle;

        // 電源ベース -> 本体の給電
        interface powerLink : PowerSupplyInterface connect
            supplier ::> powerBase.powerOut to consumer ::> kettle.body.powerIn;
    }
}
