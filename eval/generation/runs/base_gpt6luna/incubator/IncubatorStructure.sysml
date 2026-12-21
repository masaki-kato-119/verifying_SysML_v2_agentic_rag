package IncubatorStructure {
    private import ScalarValues::*;
    private import IncubatorDefinitions::*;
    private import IncubatorBehavior::*;

    part def Hood;
    part def Heater {
        port command : HeaterInputPort;
        attribute outputPower : PowerWatt; // W
    }
    part def Humidifier {
        port command : HumidifierInputPort;
    }
    part def Fan {
        port command : FanInputPort;
    }

    part def SkinTemperatureSensor {
        port measurement : SkinTemperatureSensorPort;
    }
    part def AirTemperatureSensor {
        port measurement : AirTemperatureSensorPort;
    }
    part def HumiditySensor {
        port measurement : HumiditySensorPort;
        attribute relativeHumidity : RelativeHumidityPercent; // %
    }

    part def Controller {
        port skinTemperatureInput : SkinTemperatureControllerInputPort;
        port airTemperatureInput : AirTemperatureControllerInputPort;
        port humidityInput : HumidityControllerInputPort;
        port heaterCommand : HeaterCommandPort;
        port humidifierCommand : HumidifierCommandPort;
        port fanCommand : FanCommandPort;
        port alarmCommand : AlarmCommandPort;
        port userPanel : ControllerUserPanelPort;
        port hospitalMonitor : ControllerHospitalMonitorPort;

        attribute setAirTemperature : TemperatureCelsius; // °C
        attribute setSkinTemperature : TemperatureCelsius; // °C
    }

    part def AlarmUnit {
        port command : AlarmInputPort;
        attribute soundLevel : SoundLevelDecibel; // dB
    }

    part def UserPanel {
        port connection : UserPanelPort;
    }

    part def Nurse;
    part def Newborn;

    part def HospitalMonitoringSystem {
        port connection : HospitalMonitorInputPort;
    }

    part def Incubator {
        part hood : Hood;
        part heater : Heater;
        part humidifier : Humidifier;
        part fan : Fan;
        part skinTemperatureSensor : SkinTemperatureSensor;
        part airTemperatureSensor : AirTemperatureSensor;
        part humiditySensor : HumiditySensor;
        part controller : Controller;
        part alarm : AlarmUnit;
        part userPanel : UserPanel;

        attribute setAirTemperature : TemperatureCelsius; // °C
        attribute setSkinTemperature : TemperatureCelsius; // °C
        attribute relativeHumidity : RelativeHumidityPercent; // %
        attribute heaterOutputPower : PowerWatt; // W
        attribute alarmSoundLevel : SoundLevelDecibel; // dB

        interface skinTemperatureLink : SkinTemperatureSensorLink
            connect skinTemperatureSensor.measurement to controller.skinTemperatureInput;
        interface airTemperatureLink : AirTemperatureSensorLink
            connect airTemperatureSensor.measurement to controller.airTemperatureInput;
        interface humidityLink : HumiditySensorLink
            connect humiditySensor.measurement to controller.humidityInput;
        interface heaterLink : HeaterCommandLink
            connect controller.heaterCommand to heater.command;
        interface humidifierLink : HumidifierCommandLink
            connect controller.humidifierCommand to humidifier.command;
        interface fanLink : FanCommandLink
            connect controller.fanCommand to fan.command;
        interface alarmLink : AlarmLink
            connect controller.alarmCommand to alarm.command;
        interface userPanelLink : UserPanelLink
            connect userPanel.connection to controller.userPanel;

        perform action maintainEnvironment : MaintainIncubatorEnvironment;
        state lifecycle : IncubatorLifecycle;
    }

    part def IncubatorCareEnvironment {
        part incubator : Incubator;
        part nurse : Nurse;
        part newborn : Newborn;
        part hospital : HospitalMonitoringSystem;

        interface hospitalMonitoringLink : HospitalMonitorLink
            connect incubator.controller.hospitalMonitor to hospital.connection;
    }
}
