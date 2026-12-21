package GreenhouseStructure {
    private import GreenhouseTypes::*;
    private import GreenhouseBehavior::*;
    private import GreenhouseStates::*;

    part def TemperatureSensor {
        port measurement : SensorMeasurementPort;
        attribute measuredTemperature : TemperatureC;
    }

    part def HumiditySensor {
        port measurement : SensorMeasurementPort;
        attribute measuredHumidity : HumidityPercent;
    }

    part def CO2Sensor {
        port measurement : SensorMeasurementPort;
        attribute measuredCO2Concentration : CO2ConcentrationPpm;
    }

    part def VentilationWindowActuator {
        port command : ActuatorCommandPort;
    }

    part def Heater {
        port command : ActuatorCommandPort;
        attribute heatingPower : HeatingPowerKW;
    }

    part def IrrigationPump {
        port command : ActuatorCommandPort;
        attribute irrigationFlow : IrrigationFlowLPerMin;
    }

    part def ShadingCurtain {
        port command : ActuatorCommandPort;
    }

    part def ControlUnit {
        port temperatureInput : SensorMeasurementPort;
        port humidityInput : SensorMeasurementPort;
        port co2Input : SensorMeasurementPort;
        port forecastInput : ForecastPort;
        port growerSettingsInput : SettingsPort;
        port growerAlarmOutput : AlarmPort;
        port ventilationOutput : ActuatorCommandPort;
        port heaterOutput : ActuatorCommandPort;
        port irrigationOutput : ActuatorCommandPort;
        port shadingOutput : ActuatorCommandPort;

        attribute setpointTemperature : TemperatureC = 20.0;
        attribute setpointHumidity : HumidityPercent = 65.0;
        attribute co2Concentration : CO2ConcentrationPpm = 800.0;

        state mode : GreenhouseControlMode;
        perform action maintainEnvironment : MaintainGreenhouseEnvironment;
    }

    part def GreenhouseControlSystem {
        part controller : ControlUnit;
        part temperatureSensor : TemperatureSensor;
        part humiditySensor : HumiditySensor;
        part co2Sensor : CO2Sensor;
        part ventilationWindow : VentilationWindowActuator;
        part heater : Heater;
        part irrigationPump : IrrigationPump;
        part shadingCurtain : ShadingCurtain;

        port powerInput : PowerPort;
    }

    part def Grower {
        port settingsOutput : SettingsPort;
        port alarmInput : AlarmPort;
    }

    part def WeatherService {
        port forecastOutput : ForecastPort;
    }

    part def PowerSource {
        port supplyOutput : PowerPort;
    }

    part def GreenhouseDeployment {
        part greenhouse : GreenhouseControlSystem;
        part grower : Grower;
        part weatherService : WeatherService;
        part powerSource : PowerSource;

        interface temperatureMeasurement : SensorMeasurementInterface
            connect greenhouse.temperatureSensor.measurement
            to greenhouse.controller.temperatureInput;

        interface humidityMeasurement : SensorMeasurementInterface
            connect greenhouse.humiditySensor.measurement
            to greenhouse.controller.humidityInput;

        interface co2Measurement : SensorMeasurementInterface
            connect greenhouse.co2Sensor.measurement
            to greenhouse.controller.co2Input;

        interface weatherForecast : ForecastInterface
            connect weatherService.forecastOutput
            to greenhouse.controller.forecastInput;

        interface growerSettings : GrowerSettingsInterface
            connect grower.settingsOutput
            to greenhouse.controller.growerSettingsInput;

        interface growerAlarm : GrowerAlarmInterface
            connect greenhouse.controller.growerAlarmOutput
            to grower.alarmInput;

        interface ventilationCommand : ActuatorCommandInterface
            connect greenhouse.controller.ventilationOutput
            to greenhouse.ventilationWindow.command;

        interface heatingCommand : ActuatorCommandInterface
            connect greenhouse.controller.heaterOutput
            to greenhouse.heater.command;

        interface irrigationCommand : ActuatorCommandInterface
            connect greenhouse.controller.irrigationOutput
            to greenhouse.irrigationPump.command;

        interface shadingCommand : ActuatorCommandInterface
            connect greenhouse.controller.shadingOutput
            to greenhouse.shadingCurtain.command;

        interface powerSupply : PowerSupplyInterface
            connect powerSource.supplyOutput
            to greenhouse.powerInput;
    }
}
