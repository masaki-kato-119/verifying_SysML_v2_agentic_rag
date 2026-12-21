package IncubatorBehavior {
    import IncubatorDefinitions::*;
    import IncubatorStructure::*;
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // 計算: 予熱時間 = 熱容量 × 温度差 / ヒーター出力
    calc def PreheatTime {
        in heatCapacity : HeatCapacityValue;
        in tempDifference : TemperatureDifferenceValue;
        in heaterPower : PowerValue;
        return preheatTime : DurationValue = heatCapacity * tempDifference / heaterPower;
    }

    action def MeasureEnvironment {
        out airTemp : TemperatureReading;
        out skinTemp : TemperatureReading;
        out humidity : HumidityReading;
    }
    action def DetermineTargets {
        in mode : ControlMode;
        in setting : SettingData;
        in airTemp : TemperatureReading;
        in skinTemp : TemperatureReading;
        out targetTemp : ThermodynamicTemperatureValue;
        out targetHumidity : Percent;
    }
    action def ControlActuators {
        in targetTemp : ThermodynamicTemperatureValue;
        in targetHumidity : Percent;
        in airTemp : TemperatureReading;
        in humidity : HumidityReading;
        out heaterCmd : HeaterCommand;
        out humidifierCmd : DriveCommand;
    }
    action def JudgeAndAlarm {
        in airTemp : TemperatureReading;
        in skinTemp : TemperatureReading;
        in humidity : HumidityReading;
        out alarm : AlarmSignal;
    }

    action def MaintainEnvironment {
        in mode : ControlMode;
        in setting : SettingData;
        out heaterCmd : HeaterCommand;
        out humidifierCmd : DriveCommand;
        out alarm : AlarmSignal;

        action measure : MeasureEnvironment;
        action determine : DetermineTargets;
        action control : ControlActuators;
        action judge : JudgeAndAlarm;

        bind determine.mode = mode;
        bind determine.setting = setting;

        flow measure.airTemp to determine.airTemp;
        flow measure.skinTemp to determine.skinTemp;
        flow measure.airTemp to control.airTemp;
        flow measure.humidity to control.humidity;
        flow measure.airTemp to judge.airTemp;
        flow measure.skinTemp to judge.skinTemp;
        flow measure.humidity to judge.humidity;
        flow determine.targetTemp to control.targetTemp;
        flow determine.targetHumidity to control.targetHumidity;

        bind control.heaterCmd = heaterCmd;
        bind control.humidifierCmd = humidifierCmd;
        bind judge.alarm = alarm;

        first start;
        then merge m;
        then measure;
        then determine;
        then control;
        then judge;
        then done;
    }

    // perform による割り当て
    part incubatorBehavior : Incubator {
        perform action maintain : MaintainEnvironment;
    }
}
