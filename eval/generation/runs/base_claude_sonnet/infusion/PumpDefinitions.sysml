package PumpDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // 値の型
    attribute def FlowRateRange {
        attribute minFlow : Real;   // mL/h
        attribute maxFlow : Real;   // mL/h
    }

    // 情報（アイテム）
    item def InfusionSetting {
        attribute flowRate : Real;      // mL/h
        attribute totalVolume : Real;   // mL
    }
    item def DisplayInfo {
        attribute message : String;
        attribute currentFlow : Real;
    }
    item def SpeedCommand {
        attribute rpm : Real;
    }
    item def DetectionSignal {
        attribute detected : Boolean;
    }
    item def DoseRecord {
        attribute deliveredVolume : Real;   // mL
        attribute timestamp : String;
    }

    // ポート定義
    port def SettingPort {
        out item setting : InfusionSetting;
        in item display : DisplayInfo;
    }
    port def DisplayPort {
        in item setting : InfusionSetting;
        out item display : DisplayInfo;
    }
    port def SpeedCommandOutPort {
        out item command : SpeedCommand;
    }
    port def SpeedCommandInPort {
        in item command : SpeedCommand;
    }
    port def SensorOutPort {
        out item detection : DetectionSignal;
    }
    port def SensorInPort {
        in item detection : DetectionSignal;
    }
    port def RecordOutPort {
        out item record : DoseRecord;
    }
    port def RecordInPort {
        in item record : DoseRecord;
    }

    // インタフェース定義
    interface def SettingInterface {
        end operatorSide : SettingPort;
        end controllerSide : DisplayPort;
    }
    interface def SpeedCommandInterface {
        end controllerSide : SpeedCommandOutPort;
        end motorSide : SpeedCommandInPort;
    }
    interface def DetectionInterface {
        end sensorSide : SensorOutPort;
        end controllerSide : SensorInPort;
    }
    interface def RecordInterface {
        end controllerSide : RecordOutPort;
        end networkSide : RecordInPort;
    }

    // 部品定義
    part def PumpMechanism;
    part def Motor {
        port speedIn : SpeedCommandInPort;
    }
    part def BubbleSensor {
        port detectOut : SensorOutPort;
    }
    part def OcclusionSensor {
        port detectOut : SensorOutPort;
    }
    part def Controller {
        port uiPort : DisplayPort;
        port motorCmd : SpeedCommandOutPort;
        port bubbleIn : SensorInPort;
        port occlusionIn : SensorInPort;
        port recordOut : RecordOutPort;
    }
    part def OperatorPanel {
        port settingPort : SettingPort;
    }
    part def Alarm {
        attribute volume : Real;   // dB
    }
    part def Nurse;
    part def HospitalNetwork {
        port recordIn : RecordInPort;
    }

    part def InfusionPump {
        attribute flowRange : FlowRateRange;        // mL/h
        attribute flowAccuracy : Real;              // %
        attribute batteryLife : Real;               // h
        attribute mass : MassValue;                 // kg
        attribute alarmVolume : Real;               // dB
    }
}
