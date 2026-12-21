package GreenhouseTypes {
    private import ScalarValues::*;

    attribute def TemperatureC :> Real {
        doc /* Temperature in degrees Celsius (°C). */
    }

    attribute def HumidityPercent :> Real {
        doc /* Relative humidity in percent (%). */
    }

    attribute def CO2ConcentrationPpm :> Real {
        doc /* Carbon dioxide concentration in parts per million (ppm). */
    }

    attribute def HeatingPowerKW :> Real {
        doc /* Heating power in kilowatts (kW). */
    }

    attribute def IrrigationFlowLPerMin :> Real {
        doc /* Irrigation flow in litres per minute (L/min). */
    }

    attribute def HeatTransferCoefficientWPerM2K :> Real {
        doc /* Overall heat transfer coefficient in W/(m²·K). */
    }

    attribute def AreaM2 :> Real {
        doc /* Greenhouse envelope area in square metres (m²). */
    }

    attribute def TimeMinutes :> Real {
        doc /* Time in minutes. */
    }

    item def SensorReadings {
        attribute temperature : TemperatureC;
        attribute humidity : HumidityPercent;
        attribute co2Concentration : CO2ConcentrationPpm;
    }

    item def WeatherForecast {
        attribute forecastTemperature : TemperatureC;
        attribute forecastHumidity : HumidityPercent;
        attribute forecastCO2Concentration : CO2ConcentrationPpm;
    }

    item def GrowerSettings {
        attribute setpointTemperature : TemperatureC;
        attribute setpointHumidity : HumidityPercent;
        attribute targetCO2Concentration : CO2ConcentrationPpm;
    }

    item def ControlCommands {
        attribute ventilationCommand : Real;
        attribute heatingPower : HeatingPowerKW;
        attribute irrigationFlow : IrrigationFlowLPerMin;
        attribute shadingCommand : Real;
    }

    item def Alarm {
        attribute message : String;
    }

    item def ElectricSupply {
        attribute available : Boolean;
    }

    port def SensorMeasurementPort;
    port def ForecastPort;
    port def SettingsPort;
    port def AlarmPort;
    port def ActuatorCommandPort;
    port def PowerPort;

    interface def SensorMeasurementInterface {
        end sensor : port;
        end controller : port;
        flow of SensorReadings from sensor to controller;
    }

    interface def ForecastInterface {
        end weatherService : port;
        end controller : port;
        flow of WeatherForecast from weatherService to controller;
    }

    interface def GrowerSettingsInterface {
        end grower : port;
        end controller : port;
        flow of GrowerSettings from grower to controller;
    }

    interface def GrowerAlarmInterface {
        end controller : port;
        end grower : port;
        flow of Alarm from controller to grower;
    }

    interface def ActuatorCommandInterface {
        end controller : port;
        end actuator : port;
        flow of ControlCommands from controller to actuator;
    }

    interface def PowerSupplyInterface {
        end powerSource : port;
        end greenhouse : port;
        flow of ElectricSupply from powerSource to greenhouse;
    }
}
