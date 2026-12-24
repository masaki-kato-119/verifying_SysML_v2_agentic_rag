package KettleStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import KettleBehavior::*;

    item def ElectricPower;
    item def TemperatureReading {
        attribute temperature : CelsiusTemperatureValue;
    }

    port def PowerPort {
        out item power : ElectricPower;
    }
    port def TemperaturePort {
        out item reading : TemperatureReading;
    }

    interface def PowerInterface {
        end source : PowerPort;
        end sink : ~PowerPort;
        flow source.power to sink.power;
    }
    interface def TemperatureInterface {
        end source : TemperaturePort;
        end sink : ~TemperaturePort;
        flow source.reading to sink.reading;
    }

    part def Body {
        attribute capacity : VolumeValue default 1.5 [L];
        port powerIn : ~PowerPort;
    }
    part def Heater {
        attribute ratedPower : PowerValue default 1500 [W];
    }
    part def TemperatureSensor {
        attribute temperature : CelsiusTemperatureValue;
        port readingOut : TemperaturePort;
    }
    part def Controller {
        attribute boilingThreshold : CelsiusTemperatureValue default 100 ['°C'];
        port readingIn : ~TemperaturePort;
    }
    part def Switch;

    part def PowerBase {
        port powerOut : PowerPort;
    }

    part def Kettle {
        attribute efficiency : Real default 0.85;
        port powerIn : ~PowerPort;

        part body : Body;
        part heater : Heater;
        part sensor : TemperatureSensor;
        part controller : Controller;
        part powerSwitch : Switch;

        bind powerIn = body.powerIn;

        interface measurement : TemperatureInterface connect sensor.readingOut to controller.readingIn;

        exhibit state modes : KettleStates {
            in attribute :>> temperature = sensor.temperature;
            in attribute :>> boilingThreshold = controller.boilingThreshold;
        }
    }

    part kettleSystem {
        part base : PowerBase;
        part kettle : Kettle;
        interface powerSupply : PowerInterface connect base.powerOut to kettle.powerIn;
    }
}
