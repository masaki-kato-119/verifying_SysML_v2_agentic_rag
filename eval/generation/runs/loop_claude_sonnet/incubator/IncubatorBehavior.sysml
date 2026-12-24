package IncubatorBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import IncubatorDefinitions::*;

    action def MeasureEnvironment {
        in attribute airInput : CelsiusTemperatureValue;
        in attribute skinInput : CelsiusTemperatureValue;
        in attribute humidityInput : Real;
        out attribute airTemperature : CelsiusTemperatureValue = airInput;
        out attribute skinTemperature : CelsiusTemperatureValue = skinInput;
        out attribute relativeHumidity : Real = humidityInput;
    }
    action def DecideTarget {
        in attribute mode : ControlMode;
        in attribute airSetpoint : CelsiusTemperatureValue;
        in attribute skinSetpoint : CelsiusTemperatureValue;
        in attribute airTemperature : CelsiusTemperatureValue;
        in attribute skinTemperature : CelsiusTemperatureValue;
        out attribute targetTemperature : CelsiusTemperatureValue =
            if mode == ControlMode::skinTemperatureControl ? skinSetpoint else airSetpoint;
        out attribute controlledTemperature : CelsiusTemperatureValue =
            if mode == ControlMode::skinTemperatureControl ? skinTemperature else airTemperature;
    }
    action def ControlClimate {
        in attribute targetTemperature : CelsiusTemperatureValue;
        in attribute controlledTemperature : CelsiusTemperatureValue;
        in attribute relativeHumidity : Real;
        in attribute humiditySetpoint : Real;
        out item heaterCommand : HeaterCommand;
        out item humidifierCommand : HumidifierCommand;
        out item fanCommand : FanCommand;
    }
    action def DetectAbnormality {
        in attribute airTemperature : CelsiusTemperatureValue;
        in attribute airTemperatureLimit : CelsiusTemperatureValue;
        out attribute abnormal : Boolean = airTemperature > airTemperatureLimit;
        out item alarm : AlarmSignal;
    }

    action def MaintainEnvironment {
        in attribute airInput : CelsiusTemperatureValue;
        in attribute skinInput : CelsiusTemperatureValue;
        in attribute humidityInput : Real;
        in attribute mode : ControlMode;
        in attribute airSetpoint : CelsiusTemperatureValue;
        in attribute skinSetpoint : CelsiusTemperatureValue;
        in attribute humiditySetpoint : Real;
        in attribute airTemperatureLimit : CelsiusTemperatureValue;
        out item heaterCommand : HeaterCommand;
        out item humidifierCommand : HumidifierCommand;
        out item fanCommand : FanCommand;
        out item alarm : AlarmSignal;

        first start;
        then action measure : MeasureEnvironment;
        then action decideTarget : DecideTarget;
        then action control : ControlClimate;
        then action detect : DetectAbnormality;
        then done;

        bind airInput = measure.airInput;
        bind skinInput = measure.skinInput;
        bind humidityInput = measure.humidityInput;
        bind mode = decideTarget.mode;
        bind airSetpoint = decideTarget.airSetpoint;
        bind skinSetpoint = decideTarget.skinSetpoint;
        bind humiditySetpoint = control.humiditySetpoint;
        bind airTemperatureLimit = detect.airTemperatureLimit;

        flow measure.airTemperature to decideTarget.airTemperature;
        flow measure.skinTemperature to decideTarget.skinTemperature;
        flow measure.relativeHumidity to control.relativeHumidity;
        flow measure.airTemperature to detect.airTemperature;
        flow decideTarget.targetTemperature to control.targetTemperature;
        flow decideTarget.controlledTemperature to control.controlledTemperature;

        bind heaterCommand = control.heaterCommand;
        bind humidifierCommand = control.humidifierCommand;
        bind fanCommand = control.fanCommand;
        bind alarm = detect.alarm;
    }

    state def IncubatorStates {
        entry; then preheating;

        state preheating;
        state airControl;
        state skinControl;
        state alarming;
        state stopped;

        transition preheatDone first preheating accept PreheatCompleted then airControl;
        transition toSkin first airControl accept SkinModeSelected then skinControl;
        transition toAir first skinControl accept AirModeSelected then airControl;
        transition preheatFault first preheating accept AbnormalityDetected then alarming;
        transition airFault first airControl accept AbnormalityDetected then alarming;
        transition skinFault first skinControl accept AbnormalityDetected then alarming;
        transition probeOff first skinControl accept SkinProbeDetached then alarming;
        transition probeOffAir first airControl accept SkinProbeDetached then alarming;
        transition probeOffPreheat first preheating accept SkinProbeDetached then alarming;
        transition recover first alarming accept AlarmCleared then airControl;
        transition stopPreheat first preheating accept PowerOffRequest then stopped;
        transition stopAir first airControl accept PowerOffRequest then stopped;
        transition stopSkin first skinControl accept PowerOffRequest then stopped;
        transition stopAlarm first alarming accept PowerOffRequest then stopped;
    }
}
