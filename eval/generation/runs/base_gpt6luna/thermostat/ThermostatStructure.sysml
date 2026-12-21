package ThermostatStructure {
    private import ScalarValues::*;

    item def TemperatureMeasurement {
        doc /* Temperature value expressed in degrees Celsius. */
        attribute valueCelsius : Real;
    }

    item def HeatingCommand {
        attribute enabled : Boolean;
    }

    port def TemperatureOutputPort {
        out item measurement : TemperatureMeasurement;
    }

    port def TemperatureInputPort {
        in item measurement : TemperatureMeasurement;
    }

    port def HeatingCommandOutputPort {
        out item command : HeatingCommand;
    }

    port def HeatingCommandInputPort {
        in item command : HeatingCommand;
    }

    interface def TemperatureMeasurementInterface {
        end port sensor : TemperatureOutputPort;
        end port controller : TemperatureInputPort;
    }

    interface def HeatingCommandInterface {
        end port controller : HeatingCommandOutputPort;
        end port heater : HeatingCommandInputPort;
    }

    part def TemperatureSensor {
        port measurement : TemperatureOutputPort;
    }

    part def ThermostatController {
        attribute setpointTemperatureCelsius : Real;
        attribute currentTemperatureCelsius : Real;

        port measurement : TemperatureInputPort;
        port heatingCommand : HeatingCommandOutputPort;
    }

    part def DisplayUnit {
        attribute setpointTemperatureCelsius : Real;
        attribute currentTemperatureCelsius : Real;
    }

    part def Heater {
        port command : HeatingCommandInputPort;
    }

    part def Thermostat {
        doc /* Temperature attributes are expressed in degrees Celsius. */
        attribute setpointTemperatureCelsius : Real;
        attribute currentTemperatureCelsius : Real;

        part sensor : TemperatureSensor;
        part controller : ThermostatController;
        part display : DisplayUnit;

        interface sensorToController : TemperatureMeasurementInterface
            connect sensor.measurement to controller.measurement;
    }

    part def ThermostatSystem {
        part thermostat : Thermostat;
        part heater : Heater;

        interface controllerToHeater : HeatingCommandInterface
            connect thermostat.controller.heatingCommand to heater.command;
    }

    part system : ThermostatSystem;
}
