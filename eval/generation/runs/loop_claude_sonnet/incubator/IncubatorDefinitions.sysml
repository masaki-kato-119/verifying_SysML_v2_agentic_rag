package IncubatorDefinitions {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    enum def ControlMode {
        enum airTemperatureControl;
        enum skinTemperatureControl;
    }

    item def AirTemperatureReading {
        attribute temperature : CelsiusTemperatureValue;
    }
    item def SkinTemperatureReading {
        attribute temperature : CelsiusTemperatureValue;
    }
    item def HumidityReading {
        doc /* 相対湿度の単位は % */
        attribute relativeHumidity : Real;
    }
    item def HeaterCommand {
        attribute power : PowerValue;
    }
    item def HumidifierCommand {
        attribute humidificationRatio : Real;
    }
    item def FanCommand {
        attribute speedRatio : Real;
    }
    item def SettingData {
        attribute airTemperatureSetpoint : CelsiusTemperatureValue;
        attribute skinTemperatureSetpoint : CelsiusTemperatureValue;
        attribute mode : ControlMode;
    }
    item def DisplayData;
    item def AlarmSignal;
    item def RecordData;

    item def PreheatCompleted;
    item def SkinProbeDetached;
    item def AbnormalityDetected;
    item def AlarmCleared;
    item def AirModeSelected;
    item def SkinModeSelected;
    item def PowerOffRequest;

    port def AirTemperaturePort {
        out item reading : AirTemperatureReading;
    }
    port def SkinTemperaturePort {
        out item reading : SkinTemperatureReading;
    }
    port def HumidityPort {
        out item reading : HumidityReading;
    }
    port def HeaterDrivePort {
        out item command : HeaterCommand;
    }
    port def HumidifierDrivePort {
        out item command : HumidifierCommand;
    }
    port def FanDrivePort {
        out item command : FanCommand;
    }
    port def PanelPort {
        out item setting : SettingData;
        in item display : DisplayData;
    }
    port def AlarmPort {
        out item alarm : AlarmSignal;
    }
    port def MonitoringPort {
        out item record : RecordData;
        out item alarmNotice : AlarmSignal;
    }

    interface def AirTemperatureInterface {
        end source : AirTemperaturePort;
        end sink : ~AirTemperaturePort;
        flow source.reading to sink.reading;
    }
    interface def SkinTemperatureInterface {
        end source : SkinTemperaturePort;
        end sink : ~SkinTemperaturePort;
        flow source.reading to sink.reading;
    }
    interface def HumidityInterface {
        end source : HumidityPort;
        end sink : ~HumidityPort;
        flow source.reading to sink.reading;
    }
    interface def HeaterDriveInterface {
        end source : HeaterDrivePort;
        end sink : ~HeaterDrivePort;
        flow source.command to sink.command;
    }
    interface def HumidifierDriveInterface {
        end source : HumidifierDrivePort;
        end sink : ~HumidifierDrivePort;
        flow source.command to sink.command;
    }
    interface def FanDriveInterface {
        end source : FanDrivePort;
        end sink : ~FanDrivePort;
        flow source.command to sink.command;
    }
    interface def PanelInterface {
        end panel : PanelPort;
        end controller : ~PanelPort;
        flow panel.setting to controller.setting;
        flow controller.display to panel.display;
    }
    interface def AlarmInterface {
        end source : AlarmPort;
        end sink : ~AlarmPort;
        flow source.alarm to sink.alarm;
    }
    interface def MonitoringInterface {
        end source : MonitoringPort;
        end sink : ~MonitoringPort;
        flow source.record to sink.record;
        flow source.alarmNotice to sink.alarmNotice;
    }

    calc def PreheatTime {
        in heatCapacity : HeatCapacityValue;
        in temperatureRise : TemperatureDifferenceValue;
        in heaterPower : PowerValue;
        return : DurationValue = heatCapacity * temperatureRise / heaterPower;
    }
}
