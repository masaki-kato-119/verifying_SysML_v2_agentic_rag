package KettleStructure {
    import ScalarValues::*;

    port def PowerOutputPort {
        out item suppliedPowerW : Real;
    }

    port def PowerInputPort {
        in item receivedPowerW : Real;
    }

    port def TemperatureOutputPort {
        out item measuredTemperatureCelsius : Real;
    }

    port def TemperatureInputPort {
        in item measuredTemperatureCelsius : Real;
    }

    interface def PowerDeliveryInterface {
        end source : PowerOutputPort;
        end target : PowerInputPort;
    }

    interface def TemperatureMeasurementInterface {
        end source : TemperatureOutputPort;
        end target : TemperatureInputPort;
    }

    part def Heater {
        attribute heaterPowerW : Real = 1500.0;
    }

    part def TemperatureSensor {
        port temperatureOut : TemperatureOutputPort;
    }

    part def Controller {
        port temperatureIn : TemperatureInputPort;
    }

    part def Switch;

    part def Kettle {
        attribute capacityL : Real = 1.7;
        attribute boilingThresholdCelsius : Real = 100.0;

        part heater : Heater;
        part temperatureSensor : TemperatureSensor;
        part controller : Controller;
        part switch : Switch;

        port powerIn : PowerInputPort;
    }

    part def PowerBase {
        port powerOut : PowerOutputPort;
    }

    part def KettleSystem {
        part kettle : Kettle;
        part powerBase : PowerBase;

        interface powerConnection : PowerDeliveryInterface
            connect powerBase.powerOut to kettle.powerIn;

        interface temperatureConnection : TemperatureMeasurementInterface
            connect kettle.temperatureSensor.temperatureOut
                to kettle.controller.temperatureIn;
    }
}
