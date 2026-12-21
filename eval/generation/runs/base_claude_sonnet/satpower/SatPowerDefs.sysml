package SatPowerDefs {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 属性の型 ----
    attribute def BatteryCapacityWh :> Real;      // Wh
    attribute def BusVoltageV :> Real;            // V
    attribute def DepthOfDischargePct :> Real;    // %

    // ---- 信号・アイテム ----
    item def ElectricPower {
        attribute powerW : ISQ::PowerValue;
    }
    item def ChargeDischargeFlow {
        attribute powerW : ISQ::PowerValue;
        attribute isCharging : Boolean;
    }
    item def TelemetryPacket {
        attribute busVoltage : BusVoltageV;
        attribute depthOfDischarge : DepthOfDischargePct;
        attribute generatedPower : ISQ::PowerValue;
    }
    item def LowBatteryVoltage;
    item def SunlightDetected;
    item def EclipseDetected;
    item def FaultDetected;
    item def FaultCleared;
    item def BatteryRecovered;

    // ---- ポート定義 ----
    port def GenerationPort {
        out item generation : ElectricPower;
    }
    port def GenerationInPort {
        in item generation : ElectricPower;
    }
    port def ChargePort {
        inout item flow : ChargeDischargeFlow;
    }
    port def LoadPort {
        out item supply : ElectricPower;
    }
    port def LoadInPort {
        in item supply : ElectricPower;
    }
    port def TelemetryOutPort {
        out item tm : TelemetryPacket;
    }
    port def TelemetryInPort {
        in item tm : TelemetryPacket;
    }

    // ---- インタフェース定義 ----
    interface def GenerationInterface {
        end source : GenerationPort;
        end sink : GenerationInPort;
    }
    interface def ChargeInterface {
        end pcuSide : ChargePort;
        end batterySide : ChargePort;
    }
    interface def PowerSupplyInterface {
        end source : LoadPort;
        end sink : LoadInPort;
    }
    interface def TelemetryInterface {
        end source : TelemetryOutPort;
        end sink : TelemetryInPort;
    }

    // ---- 部品定義 ----
    part def SolarPaddle {
        attribute generatedPower : ISQ::PowerValue;
        attribute mass : ISQ::MassValue;
        port gen : GenerationPort;
    }
    part def Battery {
        attribute capacityWh : BatteryCapacityWh;
        attribute depthOfDischarge : DepthOfDischargePct;
        attribute mass : ISQ::MassValue;
        port charge : ChargePort;
    }
    part def PowerControlUnit {
        attribute busVoltage : BusVoltageV;
        attribute mass : ISQ::MassValue;
        port genIn1 : GenerationInPort;
        port genIn2 : GenerationInPort;
        port batteryLink : ChargePort;
        port busOut : LoadPort;
    }
    part def PowerDistributionUnit {
        attribute busVoltage : BusVoltageV;
        attribute mass : ISQ::MassValue;
        port busIn : LoadInPort;
        port loadOut : LoadPort;
    }
    part def PowerMonitor {
        attribute mass : ISQ::MassValue;
        port tmOut : TelemetryOutPort;
    }
    part def PayloadEquipment {
        attribute consumedPower : ISQ::PowerValue;
        port powerIn : LoadInPort;
    }
    part def GroundStation {
        port tmIn : TelemetryInPort;
    }
}
