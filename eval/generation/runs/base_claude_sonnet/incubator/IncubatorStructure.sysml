package IncubatorStructure {
    import IncubatorDefinitions::*;
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    part incubatorSystem {
        part nurse : Nurse;
        part neonate : Neonate;
        part hospital : HospitalMonitoringSystem;

        part incubator : Incubator {
            attribute :>> setAirTemp = 36.0 [SI::'°C'];
            attribute :>> setSkinTemp = 36.5 [SI::'°C'];
            attribute :>> relativeHumidity : Percent = 60;
            attribute :>> heaterOutput = 100.0 [W];
            attribute :>> alarmVolume : DecibelLevel = 70;

            part hood : Hood;
            part heater : Heater;
            part humidifier : Humidifier;
            part fan : Fan;
            part skinSensor : SkinTemperatureSensor;
            part airSensor : AirTemperatureSensor;
            part humiditySensor : HumiditySensor;
            part controller : Controller;
            part alarm : Alarm;
            part displayUnit : DisplayUnit;

            // 計測: 各センサー → 制御器
            interface skinTempLink : TemperatureMeasurementInterface connect
                source ::> skinSensor.measurement to target ::> controller.skinTempIn;
            interface airTempLink : TemperatureMeasurementInterface connect
                source ::> airSensor.measurement to target ::> controller.airTempIn;
            interface humidityLink : HumidityMeasurementInterface connect
                source ::> humiditySensor.measurement to target ::> controller.humidityIn;

            // 駆動指令: 制御器 → ヒーター・加湿器・ファン
            interface heaterLink : DriveInterface connect
                source ::> controller.heaterOut to target ::> heater.drive;
            interface humidifierLink : DriveInterface connect
                source ::> controller.humidifierOut to target ::> humidifier.drive;
            interface fanLink : DriveInterface connect
                source ::> controller.fanOut to target ::> fan.drive;

            // 設定・表示: 表示・操作部 ⇔ 制御器
            interface consoleLink : SettingDisplayInterface connect
                console ::> displayUnit.console to controller ::> controller.console;

            // 警報: 制御器 → 警報器
            interface alarmLink : AlarmInterface connect
                source ::> controller.alarmOut to target ::> alarm.alarmIn;

            // 記録・警報送信: 制御器 → 病院の監視システム
            interface monitorLink : MonitorInterface connect
                source ::> controller.monitorOut to target ::> hospital.monitorIn;
        }
    }
}
