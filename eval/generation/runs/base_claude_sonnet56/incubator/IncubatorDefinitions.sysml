package IncubatorDefinitions {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    enum def ControlMode {
        enum airMode;
        enum skinMode;
    }

    item def PowerOn;
    item def PreheatComplete;
    item def SkinModeSelected;
    item def AirModeSelected;
    item def SkinSensorDetached;
    item def AbnormalDetected;
    item def AlarmReset;
    item def PowerOff;

    port def TemperaturePort {
        out attribute reading : ThermodynamicTemperatureValue;
    }

    port def SkinTemperaturePort {
        out attribute reading : ThermodynamicTemperatureValue;
        out attribute attached : Boolean;
    }

    port def HumidityPort {
        out attribute relativeHumidity : Real;
    }

    port def HeaterCommandPort {
        out attribute commandedPower : PowerValue;
    }

    port def HumidifierCommandPort {
        out attribute humidifierDuty : Real;
    }

    port def FanCommandPort {
        out attribute fanDuty : Real;
    }

    port def PanelPort {
        out attribute setAirTemperature : ThermodynamicTemperatureValue;
        out attribute setSkinTemperature : ThermodynamicTemperatureValue;
        out attribute setRelativeHumidity : Real;
        out attribute selectedMode : ControlMode;
        in attribute shownAirTemperature : ThermodynamicTemperatureValue;
        in attribute shownSkinTemperature : ThermodynamicTemperatureValue;
        in attribute shownRelativeHumidity : Real;
    }

    port def AlarmPort {
        out attribute alarmActive : Boolean;
        out attribute alarmMessage : String;
    }

    port def RecordPort {
        out attribute recordedAirTemperature : ThermodynamicTemperatureValue;
        out attribute recordedSkinTemperature : ThermodynamicTemperatureValue;
        out attribute recordedRelativeHumidity : Real;
        out attribute alarmNotice : String;
    }

    port def OperationPort {
        out attribute operationRequest : String;
    }

    port def SkinContactPort {
        out attribute bodySurfaceTemperature : ThermodynamicTemperatureValue;
    }

    interface def TemperatureInterface {
        end port sensor : TemperaturePort;
        end port receiver : ~TemperaturePort;
    }

    interface def SkinTemperatureInterface {
        end port sensor : SkinTemperaturePort;
        end port receiver : ~SkinTemperaturePort;
    }

    interface def HumidityInterface {
        end port sensor : HumidityPort;
        end port receiver : ~HumidityPort;
    }

    interface def HeaterDriveInterface {
        end port commander : HeaterCommandPort;
        end port driven : ~HeaterCommandPort;
    }

    interface def HumidifierDriveInterface {
        end port commander : HumidifierCommandPort;
        end port driven : ~HumidifierCommandPort;
    }

    interface def FanDriveInterface {
        end port commander : FanCommandPort;
        end port driven : ~FanCommandPort;
    }

    interface def PanelInterface {
        end port panel : PanelPort;
        end port control : ~PanelPort;
    }

    interface def AlarmInterface {
        end port source : AlarmPort;
        end port annunciator : ~AlarmPort;
    }

    interface def RecordInterface {
        end port source : RecordPort;
        end port sink : ~RecordPort;
    }

    interface def OperationInterface {
        end port operator : OperationPort;
        end port panel : ~OperationPort;
    }

    interface def SkinContactInterface {
        end port body : SkinContactPort;
        end port probe : ~SkinContactPort;
    }

    part def Hood {
        attribute heatCapacity : HeatCapacityValue;
    }

    part def Heater {
        attribute outputPower : PowerValue;
        attribute maximumPower : PowerValue;
        port command : ~HeaterCommandPort;
    }

    part def Humidifier {
        port command : ~HumidifierCommandPort;
    }

    part def Fan {
        port command : ~FanCommandPort;
    }

    part def SkinTemperatureSensor {
        port measurement : SkinTemperaturePort;
        port contact : ~SkinContactPort;
    }

    part def AirTemperatureSensor {
        port measurement : TemperaturePort;
    }

    part def HumiditySensor {
        port measurement : HumidityPort;
    }

    part def Controller {
        port airTemperatureInput : ~TemperaturePort;
        port skinTemperatureInput : ~SkinTemperaturePort;
        port humidityInput : ~HumidityPort;
        port heaterOutput : HeaterCommandPort;
        port humidifierOutput : HumidifierCommandPort;
        port fanOutput : FanCommandPort;
        port panelLink : ~PanelPort;
        port alarmOutput : AlarmPort;
        port recordOutput : RecordPort;
    }

    part def Alarm {
        attribute alarmVolume_dB : Real;
        port alarmInput : ~AlarmPort;
    }

    part def OperatorPanel {
        port controlLink : PanelPort;
        port operation : ~OperationPort;
    }

    part def Nurse {
        port operation : OperationPort;
    }

    part def Newborn {
        port skin : SkinContactPort;
    }

    part def HospitalMonitoringSystem {
        port recordInput : ~RecordPort;
    }
}
