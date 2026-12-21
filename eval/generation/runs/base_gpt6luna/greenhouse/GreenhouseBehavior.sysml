package GreenhouseBehavior {
    private import ScalarValues::*;
    private import GreenhouseTypes::*;

    action def MeasureEnvironment {
        out readings : SensorReadings;
    }

    action def IngestForecast {
        in readings : SensorReadings;
        in forecast : WeatherForecast;
        in settings : GrowerSettings;
        out context : EnvironmentContext;
    }

    item def EnvironmentContext {
        attribute readings : SensorReadings;
        attribute forecast : WeatherForecast;
        attribute settings : GrowerSettings;
    }

    action def DetermineControlAmounts {
        in context : EnvironmentContext;
        out commands : ControlCommands;
    }

    action def OperateActuators {
        in commands : ControlCommands;
    }

    action def MaintainGreenhouseEnvironment {
        in forecast : WeatherForecast;
        in settings : GrowerSettings;
        out readings : SensorReadings;
        out commands : ControlCommands;

        action measure : MeasureEnvironment;
        action ingest : IngestForecast;
        action determine : DetermineControlAmounts;
        action operate : OperateActuators;

        first measure then ingest;
        then determine;
        then operate;

        flow measure.readings to ingest.readings;
        flow forecast to ingest.forecast;
        flow settings to ingest.settings;
        flow ingest.context to determine.context;
        flow determine.commands to operate.commands;
        flow measure.readings to readings;
        flow determine.commands to commands;
    }

    action def CalculateRequiredHeatingPower {
        in outsideTemperature : TemperatureC;
        in setpointTemperature : TemperatureC;
        in heatTransferCoefficient : HeatTransferCoefficientWPerM2K;
        in envelopeArea : AreaM2;
        out requiredHeatingPower : HeatingPowerKW;

        requiredHeatingPower =
            heatTransferCoefficient * envelopeArea *
            (setpointTemperature - outsideTemperature) / 1000.0;
    }
}
