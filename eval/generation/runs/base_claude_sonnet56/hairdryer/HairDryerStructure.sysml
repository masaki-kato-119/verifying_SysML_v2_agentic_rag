package HairDryerStructure {
    private import ScalarValues::Real;
    private import ISQ::PowerValue;
    private import SI::W;

    item def ElectricPower;
    item def OverheatSignal;

    port def PowerPort {
        out item power : ElectricPower;
    }

    port def OverheatPort {
        out item overheat : OverheatSignal;
    }

    interface def PowerSupplyInterface {
        end port supplier : PowerPort;
        end port consumer : ~PowerPort;

        flow supplier.power to consumer.power;
    }

    interface def OverheatDetectionInterface {
        end port detector : OverheatPort;
        end port receiver : ~OverheatPort;

        flow detector.overheat to receiver.overheat;
    }

    part def Outlet {
        port powerOut : PowerPort;
    }

    part def Body {
        port powerIn : ~PowerPort;
    }

    part def FanMotor {
        attribute motorPower : PowerValue default = 100 [W];
        /* 風量 [m³/min] */
        attribute airFlowRate : Real default = 1.3;
    }

    part def Heater {
        /* ヒーター出力 [W] */
        attribute heaterPower : PowerValue default = 1000 [W];
        port overheatIn : ~OverheatPort;
    }

    part def ThermalFuse;

    part def TemperatureSensor {
        port overheatOut : OverheatPort;
    }

    part def SelectorSwitch;

    part def HairDryer {
        part body : Body;
        part fanMotor : FanMotor;
        part heater : Heater;
        part thermalFuse : ThermalFuse;
        part temperatureSensor : TemperatureSensor;
        part selectorSwitch : SelectorSwitch;

        /* 風量 [m³/min] */
        attribute airFlowRate : Real = fanMotor.airFlowRate;
        /* 吹き出し温度 [°C] */
        attribute outletTemperature : Real;
        /* 消費電力 [W] */
        attribute powerConsumption : PowerValue = heater.heaterPower + fanMotor.motorPower;

        interface overheatDetection : OverheatDetectionInterface
            connect temperatureSensor.overheatOut to heater.overheatIn;
    }

    part def DryerSystem {
        part outlet : Outlet;
        part dryer : HairDryer;

        interface powerSupply : PowerSupplyInterface
            connect outlet.powerOut to dryer.body.powerIn;
    }
}
