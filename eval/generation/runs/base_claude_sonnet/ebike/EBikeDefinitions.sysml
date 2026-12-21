package EBikeDefinitions {
    import ScalarValues::*;

    // ---- 流れるアイテム ----
    item def Measurement {
        attribute value : Real;
    }
    item def TorqueReading :> Measurement;
    item def SpeedReading :> Measurement;

    item def MotorCommand {
        attribute powerW : Real;
    }
    item def ChargeCurrent {
        attribute powerW : Real;
    }
    item def DisplayInfo {
        attribute remainingPercent : Real;
        attribute assistRatio : Real;
    }
    item def UserOperation {
        attribute assistLevel : Integer;
    }

    // ---- ポート定義 ----
    port def TorqueOutPort {
        out item reading : TorqueReading;
    }
    port def SpeedOutPort {
        out item reading : SpeedReading;
    }
    port def MotorCommandPort {
        out item command : MotorCommand;
    }
    port def ChargeSupplyPort {
        out item charge : ChargeCurrent;
    }
    port def DisplayPort {
        out item info : DisplayInfo;
        in item operation : UserOperation;
    }

    // ---- インタフェース定義 ----
    interface def TorqueInterface {
        end source : TorqueOutPort;
        end sink : ~TorqueOutPort;
    }
    interface def SpeedInterface {
        end source : SpeedOutPort;
        end sink : ~SpeedOutPort;
    }
    interface def MotorCommandInterface {
        end source : MotorCommandPort;
        end sink : ~MotorCommandPort;
    }
    interface def ChargeInterface {
        end source : ChargeSupplyPort;
        end sink : ~ChargeSupplyPort;
    }
    interface def DisplayInterface {
        end controllerSide : DisplayPort;
        end displaySide : ~DisplayPort;
    }

    // ---- 部品定義 ----
    part def Frame {
        attribute massKg : Real;
    }
    part def Motor {
        attribute massKg : Real;
        attribute ratedPowerW : Real;
        port commandIn : ~MotorCommandPort;
    }
    part def Battery {
        attribute massKg : Real;
        attribute capacityWh : Real;
        attribute ratedVoltageV : Real;
        attribute remainingPercent : Real;
        port chargeIn : ~ChargeSupplyPort;
    }
    part def Controller {
        attribute massKg : Real;
        attribute maxAssistSpeedKmh : Real;
        port torqueIn : ~TorqueOutPort;
        port speedIn : ~SpeedOutPort;
        port motorOut : MotorCommandPort;
        port displayLink : DisplayPort;
    }
    part def TorqueSensor {
        attribute massKg : Real;
        port torqueOut : TorqueOutPort;
    }
    part def SpeedSensor {
        attribute massKg : Real;
        port speedOut : SpeedOutPort;
    }
    part def Display {
        attribute massKg : Real;
        port displayLink : ~DisplayPort;
    }
    part def Rider {
        attribute massKg : Real;
    }
    part def Charger {
        port chargeOut : ChargeSupplyPort;
    }

    part def EBike {
        attribute massKg : Real;
        attribute ratedPowerW : Real;
        attribute batteryCapacityWh : Real;
        attribute ratedVoltageV : Real;
        attribute maxAssistSpeedKmh : Real;
        attribute consumptionWhPerKm : Real;
    }

    // ---- 計算定義 ----
    calc def EstimateRange {
        in capacityWh : Real;
        in consumptionWhPerKm : Real;
        return rangeKm : Real = capacityWh / consumptionWhPerKm;
    }
}
