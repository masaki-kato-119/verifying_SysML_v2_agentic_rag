package IncubatorBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import IncubatorDefinitions::*;

    action def MeasureEnvironment {
        in sensedAirTemperature : ThermodynamicTemperatureValue;
        in sensedSkinTemperature : ThermodynamicTemperatureValue;
        in sensedHumidity : Real;
        out airTemperature : ThermodynamicTemperatureValue = sensedAirTemperature;
        out skinTemperature : ThermodynamicTemperatureValue = sensedSkinTemperature;
        out humidity : Real = sensedHumidity;
    }

    action def DetermineTarget {
        in mode : ControlMode;
        in setAirTemperature : ThermodynamicTemperatureValue;
        in setSkinTemperature : ThermodynamicTemperatureValue;
        in airTemperature : ThermodynamicTemperatureValue;
        in skinTemperature : ThermodynamicTemperatureValue;
        out targetTemperature : ThermodynamicTemperatureValue =
            if mode == ControlMode::airMode ? setAirTemperature else setSkinTemperature;
        out controlledTemperature : ThermodynamicTemperatureValue =
            if mode == ControlMode::airMode ? airTemperature else skinTemperature;
    }

    action def ControlHeaterAndHumidifier {
        in targetTemperature : ThermodynamicTemperatureValue;
        in controlledTemperature : ThermodynamicTemperatureValue;
        in targetHumidity : Real;
        in humidity : Real;
        out heaterPower : PowerValue;
        out humidifierDuty : Real;
    }

    action def JudgeAndAlarm {
        in airTemperature : ThermodynamicTemperatureValue;
        in skinSensorAttached : Boolean;
        out alarmActive : Boolean =
            airTemperature > 38.0 [SI::'°C'] or not skinSensorAttached;
    }

    action def MaintainEnvironment {
        in sensedAirTemperature : ThermodynamicTemperatureValue;
        in sensedSkinTemperature : ThermodynamicTemperatureValue;
        in sensedHumidity : Real;
        in skinSensorAttached : Boolean;
        in mode : ControlMode;
        in setAirTemperature : ThermodynamicTemperatureValue;
        in setSkinTemperature : ThermodynamicTemperatureValue;
        in setHumidity : Real;
        out heaterPower : PowerValue;
        out humidifierDuty : Real;
        out alarmActive : Boolean;

        action measure : MeasureEnvironment {
            in sensedAirTemperature = MaintainEnvironment::sensedAirTemperature;
            in sensedSkinTemperature = MaintainEnvironment::sensedSkinTemperature;
            in sensedHumidity = MaintainEnvironment::sensedHumidity;
        }

        action determine : DetermineTarget {
            in mode = MaintainEnvironment::mode;
            in setAirTemperature = MaintainEnvironment::setAirTemperature;
            in setSkinTemperature = MaintainEnvironment::setSkinTemperature;
            in airTemperature;
            in skinTemperature;
        }

        action regulate : ControlHeaterAndHumidifier {
            in targetTemperature;
            in controlledTemperature;
            in targetHumidity = MaintainEnvironment::setHumidity;
            in humidity;
        }

        action judge : JudgeAndAlarm {
            in airTemperature;
            in skinSensorAttached = MaintainEnvironment::skinSensorAttached;
        }

        flow from measure.airTemperature to determine.airTemperature;
        flow from measure.skinTemperature to determine.skinTemperature;
        flow from determine.targetTemperature to regulate.targetTemperature;
        flow from determine.controlledTemperature to regulate.controlledTemperature;
        flow from measure.humidity to regulate.humidity;
        flow from measure.airTemperature to judge.airTemperature;

        first measure then determine;
        first determine then regulate;
        first regulate then judge;

        bind heaterPower = regulate.heaterPower;
        bind humidifierDuty = regulate.humidifierDuty;
        bind alarmActive = judge.alarmActive;
    }

    state def IncubatorStates {
        entry; then stopped;

        state stopped;
        state preheating;
        state airTemperatureControl;
        state skinTemperatureControl;
        state alarming;

        transition start
            first stopped
            accept PowerOn
            then preheating;

        transition preheatDone
            first preheating
            accept PreheatComplete
            then airTemperatureControl;

        transition toSkinMode
            first airTemperatureControl
            accept SkinModeSelected
            then skinTemperatureControl;

        transition toAirMode
            first skinTemperatureControl
            accept AirModeSelected
            then airTemperatureControl;

        transition sensorDetached
            first skinTemperatureControl
            accept SkinSensorDetached
            then alarming;

        transition airAbnormal
            first airTemperatureControl
            accept AbnormalDetected
            then alarming;

        transition skinAbnormal
            first skinTemperatureControl
            accept AbnormalDetected
            then alarming;

        transition preheatAbnormal
            first preheating
            accept AbnormalDetected
            then alarming;

        transition recover
            first alarming
            accept AlarmReset
            then airTemperatureControl;

        transition stopFromPreheating
            first preheating
            accept PowerOff
            then stopped;

        transition stopFromAir
            first airTemperatureControl
            accept PowerOff
            then stopped;

        transition stopFromSkin
            first skinTemperatureControl
            accept PowerOff
            then stopped;

        transition stopFromAlarm
            first alarming
            accept PowerOff
            then stopped;
    }
}
