package HairDryerStructure {
    private import ScalarValues::*;

    port def ElectricalPowerPort;
    port def OverheatSignalPort;

    interface def PowerFeedInterface {
        end outlet : ElectricalPowerPort;
        end load : ElectricalPowerPort;
    }

    interface def OverheatDetectionInterface {
        end sensor : OverheatSignalPort;
        end heater : OverheatSignalPort;
    }

    part def FanMotor;
    part def Heater {
        port overheatIn : OverheatSignalPort;
    }
    part def ThermalFuse;
    part def TemperatureSensor {
        port overheatOut : OverheatSignalPort;
    }
    part def SelectorSwitch {
        attribute position : String;
    }

    part def HairDryer {
        attribute heaterOutput_W : Real;          // W
        attribute airflow_m3PerMin : Real;        // m³/min
        attribute outletTemperature_degC : Real;  // °C

        part fanMotor : FanMotor;
        part heater : Heater;
        part thermalFuse : ThermalFuse;
        part temperatureSensor : TemperatureSensor;
        part selectorSwitch : SelectorSwitch;

        port powerIn : ElectricalPowerPort;
    }

    part def WallOutlet {
        port powerOut : ElectricalPowerPort;
    }

    part def HairDryerSystem {
        part dryer : HairDryer;
        part outlet : WallOutlet;

        interface powerFeed : PowerFeedInterface
            connect outlet.powerOut to dryer.powerIn;

        interface overheatDetection : OverheatDetectionInterface
            connect dryer.temperatureSensor.overheatOut to dryer.heater.overheatIn;
    }
}
