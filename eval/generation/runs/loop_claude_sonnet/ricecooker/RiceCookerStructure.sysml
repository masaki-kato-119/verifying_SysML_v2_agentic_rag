package RiceCookerStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import RiceCookerBehavior::*;

    item def OperationSetting;
    item def StatusDisplay;
    item def TemperatureMeasurement {
        attribute temperature : CelsiusTemperatureValue;
    }

    port def PanelPort {
        out item setting : OperationSetting;
        in item status : StatusDisplay;
    }
    port def MeasurementPort {
        out item measurement : TemperatureMeasurement;
    }

    interface def PanelControlInterface {
        end panelSide : PanelPort;
        end controllerSide : ~PanelPort;
        flow panelSide.setting to controllerSide.setting;
        flow controllerSide.status to panelSide.status;
    }
    interface def MeasurementInterface {
        end sensorSide : MeasurementPort;
        end controllerSide : ~MeasurementPort;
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
        attribute keepWarmTemperature : CelsiusTemperatureValue;
        attribute measuredTemperature : CelsiusTemperatureValue;
        port panelLink : ~PanelPort;
        port measurementIn : ~MeasurementPort;
        bind measuredTemperature = measurementIn.measurement.temperature;

        exhibit state cooking : CookingStates {
            in attribute :>> temperature = measuredTemperature;
        }
    }
    part def OperationPanel {
        port controlLink : PanelPort;
        port userLink : ~PanelPort;
    }

    part def User {
        port operation : PanelPort;
    }

    part def RiceCooker {
        /* 炊飯容量は合で表す。 */
        attribute capacityGo : Real;
        port userPort : ~PanelPort;

        part innerPot : InnerPot;
        part heater : IHHeater;
        part sensor : TemperatureSensor;
        part controller : Controller;
        part panel : OperationPanel;

        bind userPort = panel.userLink;

        interface panelToController : PanelControlInterface
            connect panel.controlLink to controller.panelLink;
        interface sensorToController : MeasurementInterface
            connect sensor.measurementOut to controller.measurementIn;
    }

    part kitchen {
        part user : User;
        part cooker : RiceCooker {
            attribute :>> capacityGo = 5.5;
            part :>> heater {
                attribute :>> outputPower = 1200 [W];
            }
            part :>> controller {
                attribute :>> keepWarmTemperature = 73 ['°C'];
            }
        }
        interface userOperation : PanelControlInterface
            connect user.operation to cooker.userPort;
    }
}
