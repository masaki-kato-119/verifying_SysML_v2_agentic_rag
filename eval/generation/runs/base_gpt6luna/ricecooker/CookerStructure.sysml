package CookerStructure {
    public import ScalarValues::*;

    item def PanelSetting {
        attribute selectedMode : Real;
    }

    item def PanelDisplay {
        attribute displayedValue : Real;
    }

    item def TemperatureMeasurement {
        attribute temperature : Real;
    }

    port def PanelControllerPort {
        in item setting : PanelSetting;
        out item display : PanelDisplay;
    }

    port def ControllerPanelPort {
        out item setting : PanelSetting;
        in item display : PanelDisplay;
    }

    port def PanelUserPort {
        in item setting : PanelSetting;
        out item display : PanelDisplay;
    }

    port def UserPanelPort {
        out item setting : PanelSetting;
        in item display : PanelDisplay;
    }

    port def TemperatureSensorPort {
        out item measurement : TemperatureMeasurement;
    }

    port def ControllerSensorPort {
        in item measurement : TemperatureMeasurement;
    }

    interface def PanelControllerInterface {
        end panel : PanelControllerPort;
        end controller : ControllerPanelPort;

        flow of PanelSetting from panel.setting to controller.setting;
        flow of PanelDisplay from controller.display to panel.display;
    }

    interface def UserPanelInterface {
        end user : UserPanelPort;
        end panel : PanelUserPort;

        flow of PanelSetting from user.setting to panel.setting;
        flow of PanelDisplay from panel.display to user.display;
    }

    interface def SensorControllerInterface {
        end sensor : TemperatureSensorPort;
        end controller : ControllerSensorPort;

        flow of TemperatureMeasurement
            from sensor.measurement to controller.measurement;
    }

    part def InnerPot;

    part def IHHeater {
        attribute heaterPower : Real;
    }

    part def TemperatureSensor {
        port controllerPort : TemperatureSensorPort;
    }

    part def Controller {
        port panelPort : ControllerPanelPort;
        port sensorPort : ControllerSensorPort;
    }

    part def OperationPanel {
        port controllerPort : PanelControllerPort;
        port userPort : PanelUserPort;
    }

    part def RiceCooker {
        attribute capacity : Real;
        attribute heaterPower : Real;
        attribute keepWarmTemperature : Real;

        part innerPot : InnerPot;
        part heater : IHHeater;
        part temperatureSensor : TemperatureSensor;
        part controller : Controller;
        part panel : OperationPanel;

        interface panelController : PanelControllerInterface
            connect panel.controllerPort to controller.panelPort;

        interface sensorController : SensorControllerInterface
            connect temperatureSensor.controllerPort to controller.sensorPort;
    }

    part def User {
        port panelPort : UserPanelPort;
    }

    part def RiceCookerContext {
        part cooker : RiceCooker;
        part user : User;

        interface userPanel : UserPanelInterface
            connect user.panelPort to cooker.panel.userPort;
    }
}
