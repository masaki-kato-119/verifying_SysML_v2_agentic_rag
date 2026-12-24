package HairDryerStructure {
    private import ISQ::*;
    private import SI::*;
    private import HairDryerBehavior::*;

    item def ElectricPower;
    item def OverheatDetection;

    port def PowerPort {
        out item power : ElectricPower;
    }
    port def OverheatPort {
        out item detection : OverheatDetection;
    }

    interface def PowerSupplyInterface {
        end source : PowerPort;
        end sink : ~PowerPort;
        flow source.power to sink.power;
    }
    interface def OverheatInterface {
        end source : OverheatPort;
        end sink : ~OverheatPort;
        flow source.detection to sink.detection;
    }

    part def Body {
        port powerIn : ~PowerPort;
    }
    part def FanMotor {
        attribute motorPower : PowerValue;
        attribute airflow : VolumeFlowRateValue;
    }
    part def Heater {
        attribute heaterPower : PowerValue;
        port overheatIn : ~OverheatPort;
    }
    part def ThermalFuse;
    part def TemperatureSensor {
        attribute measuredTemperature : CelsiusTemperatureValue;
        port overheatOut : OverheatPort;
    }
    part def SelectorSwitch;
    part def Outlet {
        port supply : PowerPort;
    }

    part def HairDryer {
        port powerInlet : ~PowerPort;

        part body : Body;
        part fanMotor : FanMotor {
            attribute :>> motorPower = 50 [W];
            attribute :>> airflow = 1.5 [m^3/min];
        }
        part heater : Heater {
            attribute :>> heaterPower = 1100 [W];
        }
        part thermalFuse : ThermalFuse;
        part temperatureSensor : TemperatureSensor {
            attribute :>> measuredTemperature default = 90 ['°C'];
        }
        part selectorSwitch : SelectorSwitch;

        attribute heaterOutput : PowerValue = heater.heaterPower;
        attribute airflow : VolumeFlowRateValue = fanMotor.airflow;
        attribute outletTemperature : CelsiusTemperatureValue = temperatureSensor.measuredTemperature;
        attribute powerConsumption : PowerValue = heater.heaterPower + fanMotor.motorPower;

        bind powerInlet = body.powerIn;
        interface overheatLine : OverheatInterface connect temperatureSensor.overheatOut to heater.overheatIn;

        exhibit state modes : HairDryerStates {
            in attribute :>> temperature = outletTemperature;
        }
    }

    part environment {
        part wallOutlet : Outlet;
        part hairDryer : HairDryer;
        interface powerLine : PowerSupplyInterface connect wallOutlet.supply to hairDryer.powerInlet;
    }
}
