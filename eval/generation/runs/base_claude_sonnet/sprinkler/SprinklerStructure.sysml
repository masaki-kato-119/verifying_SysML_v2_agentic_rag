package SprinklerStructure {
    import ScalarValues::*;

    // 属性の定義（単位は名前とコメントで示す）
    attribute def WateringRate;      // 散水量 (L/min)
    attribute def WateringDuration;  // 散水時間 (min)
    attribute def MoistureThreshold; // 土壌水分のしきい値 (%)

    // ポート定義
    port def MeasurementPort {
        out attribute measuredValue : Real;
    }

    port def ValveCommandPort {
        out attribute openCommand : Boolean;
    }

    port def RainForecastPort {
        out attribute rainProbability : Real;
    }

    // インタフェース定義
    interface def MeasurementInterface {
        end source : MeasurementPort;
        end target : ~MeasurementPort;
    }

    interface def ValveCommandInterface {
        end source : ValveCommandPort;
        end target : ~ValveCommandPort;
    }

    interface def ForecastInterface {
        end source : RainForecastPort;
        end target : ~RainForecastPort;
    }

    // 部品定義
    part def Controller {
        attribute wateringRate : Real;          // L/min
        attribute wateringDuration : Real;      // min
        attribute moistureThreshold : Real;     // %

        port soilIn : ~MeasurementPort;
        port rainIn : ~MeasurementPort;
        port forecastIn : ~RainForecastPort;
        port valveCmd1 : ValveCommandPort;
        port valveCmd2 : ValveCommandPort;
    }

    part def SolenoidValve {
        port cmdIn : ~ValveCommandPort;
    }

    part def SoilMoistureSensor {
        port measurementOut : MeasurementPort;
    }

    part def RainSensor {
        port measurementOut : MeasurementPort;
    }

    part def Piping;

    part def WaterSupply;

    part def WeatherForecastService {
        port forecastOut : RainForecastPort;
    }

    part def SprinklerSystem {
        part controller : Controller;
        part valve1 : SolenoidValve;
        part valve2 : SolenoidValve;
        part soilSensor : SoilMoistureSensor;
        part rainSensor : RainSensor;
        part piping : Piping;

        interface soilLink : MeasurementInterface connect
            source ::> soilSensor.measurementOut to target ::> controller.soilIn;
        interface rainLink : MeasurementInterface connect
            source ::> rainSensor.measurementOut to target ::> controller.rainIn;
        interface valve1Link : ValveCommandInterface connect
            source ::> controller.valveCmd1 to target ::> valve1.cmdIn;
        interface valve2Link : ValveCommandInterface connect
            source ::> controller.valveCmd2 to target ::> valve2.cmdIn;
    }

    // システム全体（外部要素を含む）
    part def SprinklerContext {
        part sprinkler : SprinklerSystem;
        part waterSupply : WaterSupply;
        part forecastService : WeatherForecastService;

        interface forecastLink : ForecastInterface connect
            source ::> forecastService.forecastOut to target ::> sprinkler.controller.forecastIn;
    }
}
