package SatPowerBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import SatPowerDefs::*;
    import SatPowerStructure::*;

    // ---- アクション ----
    action def MeasureGeneration {
        in item generation : ElectricPower;
        out attribute measuredPowerW : ISQ::PowerValue;
    }
    action def DecideChargeDischarge {
        in attribute measuredPowerW : ISQ::PowerValue;
        in attribute loadPowerW : ISQ::PowerValue;
        out item chargeCommand : ChargeDischargeFlow;
    }
    action def DistributePower {
        in item chargeCommand : ChargeDischargeFlow;
        out item supply : ElectricPower;
    }
    action def SendTelemetry {
        in attribute measuredPowerW : ISQ::PowerValue;
        in item supply : ElectricPower;
        out item tm : TelemetryPacket;
    }

    action def ManagePower {
        in item generation : ElectricPower;
        in attribute loadPowerW : ISQ::PowerValue;
        out item supply : ElectricPower;
        out item tm : TelemetryPacket;

        action measure : MeasureGeneration {
            in item generation = ManagePower::generation;
        }
        action decide : DecideChargeDischarge {
            in attribute loadPowerW = ManagePower::loadPowerW;
        }
        action distribute : DistributePower;
        action sendTm : SendTelemetry;

        first start;
        then merge m;
        then measure;
        then decide;
        then distribute;
        then sendTm;
        then done;

        flow measureToDecide from measure.measuredPowerW to decide.measuredPowerW;
        flow decideToDistribute from decide.chargeCommand to distribute.chargeCommand;
        flow measureToTm from measure.measuredPowerW to sendTm.measuredPowerW;
        flow distributeToTm from distribute.supply to sendTm.supply;
        flow distributeOut from distribute.supply to ManagePower::supply;
        flow tmOut from sendTm.tm to ManagePower::tm;
    }

    // ---- perform による割り当て ----
    part satelliteBehavior : Satellite {
        part :>> power {
            perform action managePower : ManagePower;
        }
    }

    // ---- 状態機械 ----
    state def PowerModes {
        entry; then sunlitCharging;

        state sunlitCharging;
        state eclipseDischarging;
        state powerSaving;
        state fault;

        transition sunToEclipse
            first sunlitCharging
            accept EclipseDetected
            then eclipseDischarging;

        transition eclipseToSun
            first eclipseDischarging
            accept SunlightDetected
            then sunlitCharging;

        transition eclipseToSave
            first eclipseDischarging
            accept LowBatteryVoltage
            then powerSaving;

        transition sunToSave
            first sunlitCharging
            accept LowBatteryVoltage
            then powerSaving;

        transition saveToSun
            first powerSaving
            accept SunlightDetected
            then sunlitCharging;

        transition sunToFault
            first sunlitCharging
            accept FaultDetected
            then fault;

        transition eclipseToFault
            first eclipseDischarging
            accept FaultDetected
            then fault;

        transition saveToFault
            first powerSaving
            accept FaultDetected
            then fault;

        transition faultToSave
            first fault
            accept FaultCleared
            then powerSaving;
    }

    part powerModeHolder {
        exhibit state modes : PowerModes;
    }

    // ---- 計算 ----
    // 日陰時間に必要なバッテリー容量 [Wh]
    // 必要容量 = 負荷電力 × 日陰時間 / (許容放電深度 / 100)
    calc def RequiredBatteryCapacity {
        in loadPowerW : Real;          // W
        in eclipseHours : Real;        // h
        in allowedDoDPct : Real;       // %
        return requiredWh : Real = loadPowerW * eclipseHours / (allowedDoDPct / 100.0);
    }

    attribute requiredCapacityExample : Real =
        RequiredBatteryCapacity(80.0, 0.6, 30.0);   // 80 W, 0.6 h, 30 % → 160 Wh
}
