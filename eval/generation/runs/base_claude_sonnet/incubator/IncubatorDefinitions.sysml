package IncubatorDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値の型 ----
    attribute def Percent :> Real;
    attribute def DecibelLevel :> Real;

    // ---- 計測値・指令・警報などの流れるデータ ----
    attribute def TemperatureReading {
        attribute value : ThermodynamicTemperatureValue;
    }
    attribute def HumidityReading {
        attribute value : Percent;
    }
    attribute def DriveCommand {
        attribute level : Real;
    }
    attribute def HeaterCommand :> DriveCommand {
        attribute power : PowerValue;
    }
    attribute def SettingData {
        attribute airTempSetpoint : ThermodynamicTemperatureValue;
        attribute skinTempSetpoint : ThermodynamicTemperatureValue;
        attribute humiditySetpoint : Percent;
    }
    attribute def DisplayData {
        attribute airTemp : ThermodynamicTemperatureValue;
        attribute skinTemp : ThermodynamicTemperatureValue;
        attribute humidity : Percent;
        attribute alarmActive : Boolean;
    }
    attribute def AlarmSignal {
        attribute code : String;
        attribute severity : Integer;
    }
    attribute def RecordData {
        attribute timestamp : String;
        attribute airTemp : ThermodynamicTemperatureValue;
        attribute humidity : Percent;
    }

    enum def ControlMode {
        enum airControl;
        enum skinControl;
    }

    // ---- ポート定義 ----
    port def TemperatureMeasurementPort {
        out item reading : TemperatureReading;
    }
    port def HumidityMeasurementPort {
        out item reading : HumidityReading;
    }
    port def TemperatureInputPort {
        in item reading : TemperatureReading;
    }
    port def HumidityInputPort {
        in item reading : HumidityReading;
    }
    port def DriveOutPort {
        out item command : DriveCommand;
    }
    port def DriveInPort {
        in item command : DriveCommand;
    }
    port def SettingPort {
        in item setting : SettingData;
        out item display : DisplayData;
    }
    port def ConsolePort {
        out item setting : SettingData;
        in item display : DisplayData;
    }
    port def AlarmOutPort {
        out item alarm : AlarmSignal;
    }
    port def AlarmInPort {
        in item alarm : AlarmSignal;
    }
    port def MonitorOutPort {
        out item record : RecordData;
        out item alarm : AlarmSignal;
    }
    port def MonitorInPort {
        in item record : RecordData;
        in item alarm : AlarmSignal;
    }

    // ---- インタフェース定義 ----
    interface def TemperatureMeasurementInterface {
        end source : TemperatureMeasurementPort;
        end target : TemperatureInputPort;
    }
    interface def HumidityMeasurementInterface {
        end source : HumidityMeasurementPort;
        end target : HumidityInputPort;
    }
    interface def DriveInterface {
        end source : DriveOutPort;
        end target : DriveInPort;
    }
    interface def SettingDisplayInterface {
        end console : ConsolePort;
        end controller : SettingPort;
    }
    interface def AlarmInterface {
        end source : AlarmOutPort;
        end target : AlarmInPort;
    }
    interface def MonitorInterface {
        end source : MonitorOutPort;
        end target : MonitorInPort;
    }

    // ---- 部品定義 ----
    part def Hood;
    part def Heater {
        attribute heaterPower : PowerValue;
        port drive : DriveInPort;
    }
    part def Humidifier {
        port drive : DriveInPort;
    }
    part def Fan {
        port drive : DriveInPort;
    }
    part def SkinTemperatureSensor {
        port measurement : TemperatureMeasurementPort;
        attribute attached : Boolean = true;
    }
    part def AirTemperatureSensor {
        port measurement : TemperatureMeasurementPort;
    }
    part def HumiditySensor {
        port measurement : HumidityMeasurementPort;
    }
    part def Controller {
        port skinTempIn : TemperatureInputPort;
        port airTempIn : TemperatureInputPort;
        port humidityIn : HumidityInputPort;
        port heaterOut : DriveOutPort;
        port humidifierOut : DriveOutPort;
        port fanOut : DriveOutPort;
        port console : SettingPort;
        port alarmOut : AlarmOutPort;
        port monitorOut : MonitorOutPort;
    }
    part def Alarm {
        attribute alarmVolume : DecibelLevel;
        port alarmIn : AlarmInPort;
    }
    part def DisplayUnit {
        port console : ConsolePort;
    }
    part def Nurse;
    part def Neonate;
    part def HospitalMonitoringSystem {
        port monitorIn : MonitorInPort;
    }
    part def Incubator {
        attribute setAirTemp : ThermodynamicTemperatureValue;
        attribute setSkinTemp : ThermodynamicTemperatureValue;
        attribute relativeHumidity : Percent;
        attribute heaterOutput : PowerValue;
        attribute alarmVolume : DecibelLevel;
        attribute airHeatCapacity : HeatCapacityValue;
    }
}
