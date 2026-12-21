package ThermostatStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ポート定義
    port def MeasurementPort {
        out attribute measuredTemperature : TemperatureValue;
    }

    port def HeatCommandPort {
        out attribute heatOn : Boolean;
    }

    // インタフェース定義
    interface def MeasurementInterface {
        end sensorEnd : MeasurementPort;
        end controllerEnd : ~MeasurementPort;
    }

    interface def HeatCommandInterface {
        end controllerEnd : HeatCommandPort;
        end heaterEnd : ~HeatCommandPort;
    }

    // 構成要素
    part def TemperatureSensor {
        port measurementOut : MeasurementPort;
    }

    part def Controller {
        port measurementIn : ~MeasurementPort;
        port commandOut : HeatCommandPort;
    }

    part def Display;

    part def Heater {
        port commandIn : ~HeatCommandPort;
    }

    part def Thermostat {
        attribute setTemperature : TemperatureValue;
        attribute currentTemperature : TemperatureValue;

        part sensor : TemperatureSensor;
        part controller : Controller;
        part display : Display;

        interface sensorToController : MeasurementInterface
            connect sensorEnd ::> sensor.measurementOut to controllerEnd ::> controller.measurementIn;
    }

    // 外部の暖房機を含むシステム
    part def ThermostatSystem {
        part thermostat : Thermostat;
        part heater : Heater;

        interface controllerToHeater : HeatCommandInterface
            connect controllerEnd ::> thermostat.controller.commandOut to heaterEnd ::> heater.commandIn;
    }
}
