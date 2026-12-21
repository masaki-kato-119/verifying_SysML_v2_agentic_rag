package IncubatorDefinitions {
    private import ScalarValues::*;

    attribute def TemperatureCelsius :> Real;
    attribute def RelativeHumidityPercent :> Real;
    attribute def PowerWatt :> Real;
    attribute def SoundLevelDecibel :> Real;
    attribute def FanSpeedCommand :> Real;
    attribute def AlarmCode :> Real;

    port def AirTemperatureSensorPort {
        out item value : TemperatureCelsius;
    }

    port def SkinTemperatureSensorPort {
        out item value : TemperatureCelsius;
    }

    port def HumiditySensorPort {
        out item value : RelativeHumidityPercent;
    }

    port def AirTemperatureControllerInputPort {
        in item value : TemperatureCelsius;
    }

    port def SkinTemperatureControllerInputPort {
        in item value : TemperatureCelsius;
    }

    port def HumidityControllerInputPort {
        in item value : RelativeHumidityPercent;
    }

    port def HeaterCommandPort {
        out item output : PowerWatt;
    }

    port def HeaterInputPort {
        in item output : PowerWatt;
    }

    port def HumidifierCommandPort {
        out item targetHumidity : RelativeHumidityPercent;
    }

    port def HumidifierInputPort {
        in item targetHumidity : RelativeHumidityPercent;
    }

    port def FanCommandPort {
        out item speed : FanSpeedCommand;
    }

    port def FanInputPort {
        in item speed : FanSpeedCommand;
    }

    port def AlarmCommandPort {
        out item active : Boolean;
        out item code : AlarmCode;
    }

    port def AlarmInputPort {
        in item active : Boolean;
        in item code : AlarmCode;
    }

    port def UserPanelPort {
        in item setAirTemperature : TemperatureCelsius;
        in item setSkinTemperature : TemperatureCelsius;
        out item displayedAirTemperature : TemperatureCelsius;
        out item displayedSkinTemperature : TemperatureCelsius;
        out item displayedHumidity : RelativeHumidityPercent;
        out item displayedAlarm : Boolean;
    }

    port def ControllerUserPanelPort {
        out item setAirTemperature : TemperatureCelsius;
        out item setSkinTemperature : TemperatureCelsius;
        in item displayedAirTemperature : TemperatureCelsius;
        in item displayedSkinTemperature : TemperatureCelsius;
        in item displayedHumidity : RelativeHumidityPercent;
        in item displayedAlarm : Boolean;
    }

    port def HospitalMonitorInputPort {
        in item recordedAirTemperature : TemperatureCelsius;
        in item recordedSkinTemperature : TemperatureCelsius;
        in item recordedHumidity : RelativeHumidityPercent;
        in item alarmActive : Boolean;
        in item alarmCode : AlarmCode;
    }

    port def ControllerHospitalMonitorPort {
        out item recordedAirTemperature : TemperatureCelsius;
        out item recordedSkinTemperature : TemperatureCelsius;
        out item recordedHumidity : RelativeHumidityPercent;
        out item alarmActive : Boolean;
        out item alarmCode : AlarmCode;
    }

    interface def AirTemperatureSensorLink {
        end sensor : AirTemperatureSensorPort;
        end controller : AirTemperatureControllerInputPort;
        flow of TemperatureCelsius from sensor.value to controller.value;
    }

    interface def SkinTemperatureSensorLink {
        end sensor : SkinTemperatureSensorPort;
        end controller : SkinTemperatureControllerInputPort;
        flow of TemperatureCelsius from sensor.value to controller.value;
    }

    interface def HumiditySensorLink {
        end sensor : HumiditySensorPort;
        end controller : HumidityControllerInputPort;
        flow of RelativeHumidityPercent from sensor.value to controller.value;
    }

    interface def HeaterCommandLink {
        end controller : HeaterCommandPort;
        end heater : HeaterInputPort;
        flow of PowerWatt from controller.output to heater.output;
    }

    interface def HumidifierCommandLink {
        end controller : HumidifierCommandPort;
        end humidifier : HumidifierInputPort;
        flow of RelativeHumidityPercent from controller.targetHumidity to humidifier.targetHumidity;
    }

    interface def FanCommandLink {
        end controller : FanCommandPort;
        end fan : FanInputPort;
        flow of FanSpeedCommand from controller.speed to fan.speed;
    }

    interface def AlarmLink {
        end controller : AlarmCommandPort;
        end alarm : AlarmInputPort;
        flow of Boolean from controller.active to alarm.active;
        flow of AlarmCode from controller.code to alarm.code;
    }

    interface def UserPanelLink {
        end panel : UserPanelPort;
        end controller : ControllerUserPanelPort;
        flow of TemperatureCelsius from panel.setAirTemperature to controller.setAirTemperature;
        flow of TemperatureCelsius from panel.setSkinTemperature to controller.setSkinTemperature;
        flow of TemperatureCelsius from controller.displayedAirTemperature to panel.displayedAirTemperature;
        flow of TemperatureCelsius from controller.displayedSkinTemperature to panel.displayedSkinTemperature;
        flow of RelativeHumidityPercent from controller.displayedHumidity to panel.displayedHumidity;
        flow of Boolean from controller.displayedAlarm to panel.displayedAlarm;
    }

    interface def HospitalMonitorLink {
        end controller : ControllerHospitalMonitorPort;
        end hospital : HospitalMonitorInputPort;
        flow of TemperatureCelsius from controller.recordedAirTemperature to hospital.recordedAirTemperature;
        flow of TemperatureCelsius from controller.recordedSkinTemperature to hospital.recordedSkinTemperature;
        flow of RelativeHumidityPercent from controller.recordedHumidity to hospital.recordedHumidity;
        flow of Boolean from controller.alarmActive to hospital.alarmActive;
        flow of AlarmCode from controller.alarmCode to hospital.alarmCode;
    }
}
