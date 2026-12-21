package GreenhouseStructure {
    import ScalarValues::*;
    import GreenhouseDefs::*;
    import GreenhouseBehavior::*;
    import GreenhouseStates::*;

    part def ControlUnit {
        attribute setTemperature : Celsius;
        attribute setHumidity : Percent;
        attribute co2Concentration : Ppm;
        attribute heatingOutput : KiloWatt;
        attribute irrigationAmount : LitersPerMinute;

        port temperatureIn : ~TemperatureMeasurementPort;
        port humidityIn : ~HumidityMeasurementPort;
        port co2In : ~Co2MeasurementPort;
        port forecastIn : ~ForecastPort;
        port settingsPort : ~SettingsPort;
        port ventCommandOut : ActuatorCommandPort;
        port heaterCommandOut : ActuatorCommandPort;
        port pumpCommandOut : ActuatorCommandPort;
        port curtainCommandOut : ActuatorCommandPort;
        port powerIn : ~PowerPort;

        perform action maintainEnvironment : MaintainGreenhouseEnvironment;
        exhibit state controlMode : ControlModeMachine;
    }

    part def GreenhouseSystem {
        part controlUnit : ControlUnit;
        part temperatureSensor : TemperatureSensor;
        part humiditySensor : HumiditySensor;
        part co2Sensor : Co2Sensor;
        part ventActuator : VentActuator;
        part heater : Heater;
        part irrigationPump : IrrigationPump;
        part shadeCurtain : ShadeCurtain;

        part grower : Grower;
        part weatherService : WeatherService;
        part powerSupply : PowerSupply;

        interface tempLink : TemperatureLink
            connect sensorSide ::> temperatureSensor.measurementOut
                 to unitSide ::> controlUnit.temperatureIn;
        interface humidityLink : HumidityLink
            connect sensorSide ::> humiditySensor.measurementOut
                 to unitSide ::> controlUnit.humidityIn;
        interface co2Link : Co2Link
            connect sensorSide ::> co2Sensor.measurementOut
                 to unitSide ::> controlUnit.co2In;
        interface ventLink : CommandLink
            connect unitSide ::> controlUnit.ventCommandOut
                 to actuatorSide ::> ventActuator.commandIn;
        interface heaterLink : CommandLink
            connect unitSide ::> controlUnit.heaterCommandOut
                 to actuatorSide ::> heater.commandIn;
        interface pumpLink : CommandLink
            connect unitSide ::> controlUnit.pumpCommandOut
                 to actuatorSide ::> irrigationPump.commandIn;
        interface curtainLink : CommandLink
            connect unitSide ::> controlUnit.curtainCommandOut
                 to actuatorSide ::> shadeCurtain.commandIn;
        interface forecastLink : ForecastLink
            connect serviceSide ::> weatherService.forecastOut
                 to unitSide ::> controlUnit.forecastIn;
        interface settingsLink : SettingsLink
            connect growerSide ::> grower.settingsPort
                 to unitSide ::> controlUnit.settingsPort;
        interface powerLink : PowerLink
            connect supplySide ::> powerSupply.powerOut
                 to loadSide ::> controlUnit.powerIn;
    }

    part greenhouse : GreenhouseSystem;
}
