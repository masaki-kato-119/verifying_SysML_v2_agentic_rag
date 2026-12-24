package IncubatorStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import IncubatorDefinitions::*;
    private import IncubatorBehavior::*;

    part def Hood {
        attribute heatCapacity : HeatCapacityValue default 12000 [J/K];
    }
    part def Heater {
        attribute heaterPower : PowerValue default 250 [W];
        port drive : ~HeaterDrivePort;
    }
    part def Humidifier {
        port drive : ~HumidifierDrivePort;
    }
    part def Fan {
        port drive : ~FanDrivePort;
    }
    part def SkinTemperatureSensor {
        attribute measuredTemperature : CelsiusTemperatureValue default 36.5 ['°C'];
        port output : SkinTemperaturePort;
    }
    part def AirTemperatureSensor {
        attribute measuredTemperature : CelsiusTemperatureValue default 34.0 ['°C'];
        port output : AirTemperaturePort;
    }
    part def HumiditySensor {
        doc /* 相対湿度の単位は % */
        attribute measuredHumidity : Real default 60.0;
        port output : HumidityPort;
    }
    part def Controller {
        attribute mode : ControlMode default ControlMode::airTemperatureControl;
        attribute airTemperatureSetpoint : CelsiusTemperatureValue default 34.0 ['°C'];
        attribute skinTemperatureSetpoint : CelsiusTemperatureValue default 36.5 ['°C'];
        attribute humiditySetpoint : Real default 60.0;
        attribute airTemperatureLimit : CelsiusTemperatureValue default 38.0 ['°C'];
        port airTemperatureInput : ~AirTemperaturePort;
        port skinTemperatureInput : ~SkinTemperaturePort;
        port humidityInput : ~HumidityPort;
        port heaterDrive : HeaterDrivePort;
        port humidifierDrive : HumidifierDrivePort;
        port fanDrive : FanDrivePort;
        port panelLink : ~PanelPort;
        port alarmOutput : AlarmPort;
        port monitoringOutput : MonitoringPort;
    }
    part def AlarmUnit {
        attribute alarmVolume default 70 [dB];
        attribute alarmDelay : DurationValue default 5 [s];
        port input : ~AlarmPort;
    }
    part def OperationPanel {
        port controllerLink : PanelPort;
        port userLink : ~PanelPort;
    }

    part def Incubator {
        attribute ambientTemperature : CelsiusTemperatureValue default 24.0 ['°C'];

        port nurseInterface : ~PanelPort;
        port monitoringInterface : MonitoringPort;

        part hood : Hood;
        part heater : Heater;
        part humidifier : Humidifier;
        part fan : Fan;
        part skinSensor : SkinTemperatureSensor;
        part airSensor : AirTemperatureSensor;
        part humiditySensor : HumiditySensor;
        part controller : Controller;
        part alarmUnit : AlarmUnit;
        part panel : OperationPanel;

        interface airLink : AirTemperatureInterface connect airSensor.output to controller.airTemperatureInput;
        interface skinLink : SkinTemperatureInterface connect skinSensor.output to controller.skinTemperatureInput;
        interface humidityLink : HumidityInterface connect humiditySensor.output to controller.humidityInput;
        interface heaterLink : HeaterDriveInterface connect controller.heaterDrive to heater.drive;
        interface humidifierLink : HumidifierDriveInterface connect controller.humidifierDrive to humidifier.drive;
        interface fanLink : FanDriveInterface connect controller.fanDrive to fan.drive;
        interface panelLink : PanelInterface connect panel.controllerLink to controller.panelLink;
        interface alarmLink : AlarmInterface connect controller.alarmOutput to alarmUnit.input;

        bind nurseInterface = panel.userLink;
        bind monitoringInterface = controller.monitoringOutput;

        attribute preheatDuration : DurationValue =
            PreheatTime(hood.heatCapacity, controller.airTemperatureSetpoint - ambientTemperature, heater.heaterPower);

        perform action maintain : MaintainEnvironment {
            in attribute :>> airInput = airSensor.measuredTemperature;
            in attribute :>> skinInput = skinSensor.measuredTemperature;
            in attribute :>> humidityInput = humiditySensor.measuredHumidity;
            in attribute :>> mode = controller.mode;
            in attribute :>> airSetpoint = controller.airTemperatureSetpoint;
            in attribute :>> skinSetpoint = controller.skinTemperatureSetpoint;
            in attribute :>> humiditySetpoint = controller.humiditySetpoint;
            in attribute :>> airTemperatureLimit = controller.airTemperatureLimit;
        }
        exhibit state modes : IncubatorStates;
    }

    part def Nurse {
        port operation : PanelPort;
    }
    part def Neonate;
    part def HospitalMonitoringSystem {
        port input : ~MonitoringPort;
    }

    part neonatalCareContext {
        part incubator : Incubator;
        part nurse : Nurse;
        part neonate : Neonate;
        part hospitalMonitor : HospitalMonitoringSystem;

        interface nurseLink : PanelInterface connect nurse.operation to incubator.nurseInterface;
        interface hospitalLink : MonitoringInterface connect incubator.monitoringInterface to hospitalMonitor.input;
    }
}
