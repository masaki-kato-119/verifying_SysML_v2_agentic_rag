package RiceCookerStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- ポート定義 ----
    port def SettingDisplayPort {
        in item setting : ScalarValues::String;
        out item display : ScalarValues::String;
    }

    port def MeasurementPort {
        out attribute temperature : ThermodynamicTemperatureValue;
    }

    // ---- インタフェース定義 ----
    interface def PanelControllerInterface {
        end panelSide : SettingDisplayPort;
        end controllerSide : ~SettingDisplayPort;
    }

    interface def SensorControllerInterface {
        end sensorSide : MeasurementPort;
        end controllerSide : ~MeasurementPort;
    }

    // ---- 部品定義 ----
    part def InnerPot;

    part def IHHeater {
        attribute heaterPower : PowerValue;
    }

    part def TemperatureSensor {
        port measurementOut : MeasurementPort;
    }

    part def Controller {
        port panelPort : ~SettingDisplayPort;
        port sensorPort : ~MeasurementPort;
    }

    part def OperationPanel {
        port controllerPort : SettingDisplayPort;
    }

    part def User;

    part def RiceCooker {
        attribute capacityGo : ScalarValues::Real;
        attribute heaterPower : PowerValue = 1200 [W];
        attribute keepWarmTemperature : ThermodynamicTemperatureValue = 72 ['°C'];

        part innerPot : InnerPot;
        part heater : IHHeater;
        part sensor : TemperatureSensor;
        part controller : Controller;
        part panel : OperationPanel;

        interface panelToController : PanelControllerInterface connect
            panelSide ::> panel.controllerPort to controllerSide ::> controller.panelPort;

        interface sensorToController : SensorControllerInterface connect
            sensorSide ::> sensor.measurementOut to controllerSide ::> controller.sensorPort;
    }

    part def RiceCookerSystem {
        part user : User;
        part cooker : RiceCooker;
    }
}
