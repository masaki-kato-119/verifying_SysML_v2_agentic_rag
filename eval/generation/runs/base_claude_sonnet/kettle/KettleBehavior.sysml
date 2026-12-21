package KettleBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import KettleStructure::*;

    // ---- 状態機械で使う信号 ----
    attribute def SwitchOnSignal;
    attribute def BoilReachedSignal;
    attribute def DryHeatingSignal;

    // ---- 状態: オフ、加熱中、保温 ----
    state def KettleStates {
        entry action initial;

        state off;
        state heating;
        state keepWarm;

        transition initial then off;

        transition switchToHeating
            first off
            accept SwitchOnSignal
            then heating;

        transition boiled
            first heating
            accept BoilReachedSignal
            then off;

        transition dryHeatingStop
            first heating
            accept DryHeatingSignal
            then off;

        transition keepWarmDryStop
            first keepWarm
            accept DryHeatingSignal
            then off;
    }

    // ---- 計算: 沸騰までの時間 ----
    // 水量[L]・温度差[K]・ヒーター出力[W]・効率[-]から秒を求める
    calc def BoilingTime {
        in waterVolumeL : Real;          // 水量 [L]（1 L = 1 kg とする）
        in temperatureDifferenceK : Real; // 温度差 [K]
        in heaterPowerW : Real;          // ヒーター出力 [W]
        in efficiency : Real;            // 効率 (0..1)
        attribute waterDensityKgPerL : Real = 1.0;
        attribute specificHeatJPerKgK : Real = 4186.0;
        return boilingTimeS : Real =
            (waterVolumeL * waterDensityKgPerL * specificHeatJPerKgK * temperatureDifferenceK)
            / (heaterPowerW * efficiency);
    }

    // ---- 要求 ----
    requirement def BoilTimeRequirement {
        doc /* 水を所定時間内に沸かす */
        subject kettle : Kettle;
        attribute boilingTimeLimitS : Real;
        attribute actualBoilingTimeS : Real;
        require constraint { actualBoilingTimeS <= boilingTimeLimitS }
    }

    requirement <'REQ-KETTLE-001'> boilOneLiterInFiveMinutes : BoilTimeRequirement {
        doc /* 1 L の水を 5 分以内に沸かす */
        subject kettle : Kettle;
        attribute :>> boilingTimeLimitS = 300.0;
        // 20 °C -> 100 °C（温度差 80 K）、効率 0.85 として計算
        attribute :>> actualBoilingTimeS =
            BoilingTime(1.0, 80.0, 1200.0, 0.85);
    }

    part kettleUnderTest : Kettle;

    satisfy boilOneLiterInFiveMinutes by kettleUnderTest;
}
