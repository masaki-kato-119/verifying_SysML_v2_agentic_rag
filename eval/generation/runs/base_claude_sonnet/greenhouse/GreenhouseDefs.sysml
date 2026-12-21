package GreenhouseDefs {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値の型 ----
    attribute def Celsius :> Real;
    attribute def Percent :> Real;
    attribute def Ppm :> Real;
    attribute def KiloWatt :> Real;
    attribute def LitersPerMinute :> Real;

    // ---- 流れる情報 ----
    item def TemperatureReading { attribute value : Celsius; }
    item def HumidityReading { attribute value : Percent; }
    item def Co2Reading { attribute value : Ppm; }
    item def ActuatorCommand { attribute level : Real; }
    item def Forecast {
        attribute outdoorTemperature : Celsius;
        attribute solarRadiation : Real;
    }
    item def Setpoints {
        attribute setTemperature : Celsius;
        attribute setHumidity : Percent;
    }
    item def Alarm { attribute code : String; }
    item def PowerFlow { attribute watts : Real; }

    // ---- ポート定義 ----
    port def TemperatureMeasurementPort { out item reading : TemperatureReading; }
    port def HumidityMeasurementPort { out item reading : HumidityReading; }
    port def Co2MeasurementPort { out item reading : Co2Reading; }
    port def ActuatorCommandPort { out item command : ActuatorCommand; }
    port def ForecastPort { out item forecast : Forecast; }
    port def SettingsPort {
        out item setpoints : Setpoints;
        in item alarm : Alarm;
    }
    port def PowerPort { out item power : PowerFlow; }

    // ---- インタフェース定義 ----
    interface def TemperatureLink {
        end sensorSide : TemperatureMeasurementPort;
        end unitSide : ~TemperatureMeasurementPort;
    }
    interface def HumidityLink {
        end sensorSide : HumidityMeasurementPort;
        end unitSide : ~HumidityMeasurementPort;
    }
    interface def Co2Link {
        end sensorSide : Co2MeasurementPort;
        end unitSide : ~Co2MeasurementPort;
    }
    interface def CommandLink {
        end unitSide : ActuatorCommandPort;
        end actuatorSide : ~ActuatorCommandPort;
    }
    interface def ForecastLink {
        end serviceSide : ForecastPort;
        end unitSide : ~ForecastPort;
    }
    interface def SettingsLink {
        end growerSide : SettingsPort;
        end unitSide : ~SettingsPort;
    }
    interface def PowerLink {
        end supplySide : PowerPort;
        end loadSide : ~PowerPort;
    }

    // ---- 部品定義 ----
    part def TemperatureSensor { port measurementOut : TemperatureMeasurementPort; }
    part def HumiditySensor { port measurementOut : HumidityMeasurementPort; }
    part def Co2Sensor { port measurementOut : Co2MeasurementPort; }

    part def VentActuator {
        port commandIn : ~ActuatorCommandPort;
        attribute openingRatio : Percent;
    }
    part def Heater {
        port commandIn : ~ActuatorCommandPort;
        attribute heatingOutput : KiloWatt;
    }
    part def IrrigationPump {
        port commandIn : ~ActuatorCommandPort;
        attribute flowRate : LitersPerMinute;
    }
    part def ShadeCurtain {
        port commandIn : ~ActuatorCommandPort;
        attribute closedRatio : Percent;
    }

    part def Grower { port settingsPort : SettingsPort; }
    part def WeatherService { port forecastOut : ForecastPort; }
    part def PowerSupply { port powerOut : PowerPort; }
}
