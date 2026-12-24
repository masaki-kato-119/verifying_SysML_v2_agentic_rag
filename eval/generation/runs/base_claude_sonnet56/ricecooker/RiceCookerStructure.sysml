package RiceCookerStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def Setting {
        attribute keepWarmSetting : CelsiusTemperatureValue;
    }

    item def Status {
        attribute message : String;
    }

    item def Measurement {
        attribute temperature : CelsiusTemperatureValue;
    }

    port def PanelPort {
        out item setting : Setting;
        in item status : Status;
    }

    port def MeasurementPort {
        out item measurement : Measurement;
    }

    interface def PanelControlInterface {
        end port panelSide : PanelPort;
        end port controllerSide : ~PanelPort;

        flow panelSide.setting to controllerSide.setting;
        flow controllerSide.status to panelSide.status;
    }

    interface def MeasurementInterface {
        end port sensorSide : MeasurementPort;
        end port controllerSide : ~MeasurementPort;

        flow sensorSide.measurement to controllerSide.measurement;
    }

    part def InnerPot;

    part def IHHeater {
        attribute outputPower : PowerValue;
    }

    part def TemperatureSensor {
        port measurementOut : MeasurementPort;
    }

    part def Controller {
        port panelIn : ~PanelPort;
        port measurementIn : ~MeasurementPort;
    }

    part def OperationPanel {
        port controlPort : PanelPort;
    }

    part def User;

    part def RiceCooker {
        attribute cookingCapacityGo : Real;
        attribute keepWarmTemperature : CelsiusTemperatureValue;

        part innerPot : InnerPot;
        part heater : IHHeater;
        part sensor : TemperatureSensor;
        part controller : Controller;
        part panel : OperationPanel;

        interface panelControl : PanelControlInterface
            connect panel.controlPort to controller.panelIn;

        interface sensing : MeasurementInterface
            connect sensor.measurementOut to controller.measurementIn;
    }
}
