package GreenhouseBehavior {
    import ScalarValues::*;
    import GreenhouseDefs::*;

    action def MeasureEnvironment {
        out item temperature : TemperatureReading;
        out item humidity : HumidityReading;
        out item co2 : Co2Reading;
    }

    action def IngestForecast {
        in item rawForecast : Forecast;
        out item forecast : Forecast;
    }

    action def DecideControl {
        in item temperature : TemperatureReading;
        in item humidity : HumidityReading;
        in item co2 : Co2Reading;
        in item forecast : Forecast;
        in item setpoints : Setpoints;
        out item ventCommand : ActuatorCommand;
        out item heaterCommand : ActuatorCommand;
        out item pumpCommand : ActuatorCommand;
        out item curtainCommand : ActuatorCommand;
    }

    action def DriveActuators {
        in item ventCommand : ActuatorCommand;
        in item heaterCommand : ActuatorCommand;
        in item pumpCommand : ActuatorCommand;
        in item curtainCommand : ActuatorCommand;
    }

    action def MaintainGreenhouseEnvironment {
        in item rawForecast : Forecast;
        in item setpoints : Setpoints;

        action measure : MeasureEnvironment;
        action ingest : IngestForecast;
        action decide : DecideControl;
        action actuate : DriveActuators;

        bind ingest.rawForecast = rawForecast;
        bind decide.setpoints = setpoints;

        first start;
        then measure;
        then ingest;
        then decide;
        then actuate;
        then done;

        flow measure.temperature to decide.temperature;
        flow measure.humidity to decide.humidity;
        flow measure.co2 to decide.co2;
        flow ingest.forecast to decide.forecast;
        flow decide.ventCommand to actuate.ventCommand;
        flow decide.heaterCommand to actuate.heaterCommand;
        flow decide.pumpCommand to actuate.pumpCommand;
        flow decide.curtainCommand to actuate.curtainCommand;
    }

    // ---- 計算: 必要暖房出力 [kW] = U * A * (室温 - 外気温) / 1000 ----
    calc def RequiredHeatingPower {
        in thermalTransmittance : Real;   // 熱貫流率 [W/(m^2*K)]
        in surfaceArea : Real;            // 面積 [m^2]
        in insideTemperature : Real;      // 設定温度 [°C]
        in outsideTemperature : Real;     // 外気温 [°C]
        return requiredPower : Real =
            thermalTransmittance * surfaceArea
            * (insideTemperature - outsideTemperature) / 1000.0;
    }
}
