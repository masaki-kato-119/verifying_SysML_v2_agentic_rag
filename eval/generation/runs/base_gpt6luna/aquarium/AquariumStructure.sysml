package AquariumStructure {
    port def TemperatureMeasurementOutPort {
        out item measuredTemperatureC : ScalarValues::Real;
    }

    port def TemperatureMeasurementInPort {
        in item measuredTemperatureC : ScalarValues::Real;
    }

    port def HeaterCommandOutPort {
        out item targetTemperatureC : ScalarValues::Real;
    }

    port def HeaterCommandInPort {
        in item targetTemperatureC : ScalarValues::Real;
    }

    port def LightingCommandOutPort {
        out item lightingDurationH : ScalarValues::Real;
    }

    port def LightingCommandInPort {
        in item lightingDurationH : ScalarValues::Real;
    }

    port def FeederCommandOutPort {
        out item feedingAmountG : ScalarValues::Real;
    }

    port def FeederCommandInPort {
        in item feedingAmountG : ScalarValues::Real;
    }

    interface def SensorToControllerInterface {
        end port sensor : TemperatureMeasurementOutPort;
        end port controller : TemperatureMeasurementInPort;
    }

    interface def ControllerToHeaterInterface {
        end port controller : HeaterCommandOutPort;
        end port heater : HeaterCommandInPort;
    }

    interface def ControllerToLightingInterface {
        end port controller : LightingCommandOutPort;
        end port lighting : LightingCommandInPort;
    }

    interface def ControllerToFeederInterface {
        end port controller : FeederCommandOutPort;
        end port feeder : FeederCommandInPort;
    }

    part def Controller {
        port measurement : TemperatureMeasurementInPort;
        port heaterCommand : HeaterCommandOutPort;
        port lightingCommand : LightingCommandOutPort;
        port feederCommand : FeederCommandOutPort;
    }

    part def WaterTemperatureSensor {
        port measurement : TemperatureMeasurementOutPort;
    }

    part def Heater {
        port command : HeaterCommandInPort;
    }

    part def Lighting {
        port command : LightingCommandInPort;
    }

    part def AutomaticFeeder {
        port command : FeederCommandInPort;
    }

    part def FiltrationPump {
    }

    part def Keeper {
    }
}
