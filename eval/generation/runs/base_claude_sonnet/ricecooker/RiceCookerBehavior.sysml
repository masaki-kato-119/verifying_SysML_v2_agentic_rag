package RiceCookerBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import RiceCookerStructure::*;

    // ---- シグナル（イベント） ----
    item def StartSignal;
    item def ElapsedSignal;
    item def BoilingDetectedSignal;
    item def FinishSignal;
    item def CancelSignal;

    // ---- 炊飯の状態機械 ----
    state def CookingStates {
        entry action initial;

        state standby;
        state soaking;
        state heating;
        state steaming;
        state keepWarm;

        transition initial then standby;

        transition standbyToSoaking
            first standby
            accept StartSignal
            then soaking;

        transition soakingToHeating
            first soaking
            accept ElapsedSignal
            then heating;

        transition heatingToSteaming
            first heating
            accept BoilingDetectedSignal
            then steaming;

        transition steamingToKeepWarm
            first steaming
            accept FinishSignal
            then keepWarm;

        transition soakingToStandby
            first soaking
            accept CancelSignal
            then standby;

        transition heatingToStandby
            first heating
            accept CancelSignal
            then standby;

        transition steamingToStandby
            first steaming
            accept CancelSignal
            then standby;

        transition keepWarmToStandby
            first keepWarm
            accept CancelSignal
            then standby;
    }

    // ---- 要求 ----
    requirement def KeepWarmTemperatureRequirement {
        doc /* 保温温度を 70〜75 °C に保つ。 */
        attribute keepWarmTemperature : ThermodynamicTemperatureValue;
        require constraint keepWarmRange {
            keepWarmTemperature >= 70 ['°C'] and keepWarmTemperature <= 75 ['°C']
        }
    }

    requirement keepWarmReq : KeepWarmTemperatureRequirement {
        doc /* 保温温度を 70〜75 °C に保つ。 */
        attribute redefines keepWarmTemperature;
    }

    // 要求 ID を持つ要求の記述
    requirement def <'REQ-RC-001'> KeepWarmRequirementWithId :> KeepWarmTemperatureRequirement;

    part ricecookerInstance : RiceCooker {
        satisfy requirement keepWarmReq by ricecookerInstance {
            // 保温温度の属性を要求の属性に対応付ける
        }
    }
}
