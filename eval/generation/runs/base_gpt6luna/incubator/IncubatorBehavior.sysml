package IncubatorBehavior {
    private import ScalarValues::*;
    private import IncubatorDefinitions::*;

    enum def TemperatureControlMode {
        AirTemperature;
        SkinTemperature;
    }

    action def MeasureEnvironment {
        out attribute measuredAirTemperature : TemperatureCelsius;
        out attribute measuredSkinTemperature : TemperatureCelsius;
        out attribute measuredHumidity : RelativeHumidityPercent;
    }

    action def SelectEnvironmentTargets {
        in attribute measuredAirTemperature : TemperatureCelsius;
        in attribute measuredSkinTemperature : TemperatureCelsius;
        in attribute controlMode : TemperatureControlMode;
        in attribute setAirTemperature : TemperatureCelsius;
        in attribute setSkinTemperature : TemperatureCelsius;
        out attribute targetTemperature : TemperatureCelsius;
        out attribute targetHumidity : RelativeHumidityPercent;
    }

    action def ControlHeaterAndHumidifier {
        in attribute targetTemperature : TemperatureCelsius;
        in attribute targetHumidity : RelativeHumidityPercent;
        in attribute measuredAirTemperature : TemperatureCelsius;
        out attribute heaterCommand : PowerWatt;
        out attribute humidifierCommand : RelativeHumidityPercent;
        out attribute fanCommand : FanSpeedCommand;
    }

    action def DetectAbnormalityAndAlarm {
        in attribute measuredAirTemperature : TemperatureCelsius;
        in attribute measuredSkinTemperature : TemperatureCelsius;
        in attribute measuredHumidity : RelativeHumidityPercent;
        out attribute alarmActive : Boolean;
        out attribute alarmCode : AlarmCode;
    }

    action def MaintainIncubatorEnvironment {
        in attribute airTemperature : TemperatureCelsius;
        in attribute skinTemperature : TemperatureCelsius;
        in attribute humidity : RelativeHumidityPercent;
        in attribute controlMode : TemperatureControlMode;
        in attribute setAirTemperature : TemperatureCelsius;
        in attribute setSkinTemperature : TemperatureCelsius;
        out attribute heaterOutput : PowerWatt;
        out attribute humidifierTarget : RelativeHumidityPercent;
        out attribute fanSpeed : FanSpeedCommand;
        out attribute alarmActive : Boolean;
        out attribute alarmCode : AlarmCode;

        action measure : MeasureEnvironment;
        action selectTargets : SelectEnvironmentTargets;
        action controlActuators : ControlHeaterAndHumidifier;
        action checkAbnormality : DetectAbnormalityAndAlarm;

        first measure then selectTargets then controlActuators then checkAbnormality;
    }

    event def PreheatComplete;
    event def SkinTemperatureSensorDetached;
    event def StopRequested;
    event def AbnormalConditionDetected;

    state def IncubatorLifecycle {
        state Preparing;
        state AirTemperatureControl;
        state SkinTemperatureControl;
        state Alarm;
        state Stopped;

        transition preheatFinished
            first Preparing
            accept PreheatComplete
            then AirTemperatureControl;

        transition selectSkinTemperatureControl
            first AirTemperatureControl
            accept TemperatureControlMode::SkinTemperature
            then SkinTemperatureControl;

        transition selectAirTemperatureControl
            first SkinTemperatureControl
            accept TemperatureControlMode::AirTemperature
            then AirTemperatureControl;

        transition detachedSensorAlarm
            first SkinTemperatureControl
            accept SkinTemperatureSensorDetached
            then Alarm;

        transition abnormalityAlarm
            first AirTemperatureControl
            accept AbnormalConditionDetected
            then Alarm;

        transition stopFromPreparing
            first Preparing
            accept StopRequested
            then Stopped;

        transition stopFromAirControl
            first AirTemperatureControl
            accept StopRequested
            then Stopped;

        transition stopFromSkinControl
            first SkinTemperatureControl
            accept StopRequested
            then Stopped;

        transition stopFromAlarm
            first Alarm
            accept StopRequested
            then Stopped;
    }
}
