package WaterDefs {
    import ScalarValues::*;

    // 流れる品目
    item def RawWater {
        attribute turbidity : Real;
    }
    item def TreatedWater {
        attribute turbidity : Real;
        attribute residualChlorine : Real;
    }
    item def MeasurementData {
        attribute value : Real;
    }
    item def OperationCommand {
        attribute command : String;
    }
    item def OperatorAction {
        attribute action : String;
    }
    item def AlarmSignal {
        attribute message : String;
    }

    // ポート定義
    port def RawWaterOutPort {
        out item water : RawWater;
    }
    port def RawWaterInPort {
        in item water : RawWater;
    }
    port def MeasurementOutPort {
        out item data : MeasurementData;
    }
    port def MeasurementInPort {
        in item data : MeasurementData;
    }
    port def CommandOutPort {
        out item command : OperationCommand;
    }
    port def CommandInPort {
        in item command : OperationCommand;
    }
    port def TreatedWaterOutPort {
        out item water : TreatedWater;
    }
    port def TreatedWaterInPort {
        in item water : TreatedWater;
    }
    port def OperatorConsolePort {
        out item action : OperatorAction;
        in item alarm : AlarmSignal;
    }
    port def ConsoleOperatorPort {
        in item action : OperatorAction;
        out item alarm : AlarmSignal;
    }

    // インタフェース定義
    interface def RawWaterInterface {
        end source : RawWaterOutPort;
        end target : RawWaterInPort;
    }
    interface def MeasurementInterface {
        end sensor : MeasurementOutPort;
        end monitor : MeasurementInPort;
    }
    interface def CommandInterface {
        end monitor : CommandOutPort;
        end device : CommandInPort;
    }
    interface def TreatedWaterInterface {
        end source : TreatedWaterOutPort;
        end target : TreatedWaterInPort;
    }
    interface def OperatorInterface {
        end operator : OperatorConsolePort;
        end console : ConsoleOperatorPort;
    }

    // 部品定義
    part def IntakePump {
        attribute capacityPerDay : Real;   // m3/日
        port rawIn : RawWaterInPort;
        port command : CommandInPort;
        port waterOut : RawWaterOutPort;
    }
    part def CoagulationTank {
        attribute capacityPerDay : Real;   // m3/日
        port waterIn : RawWaterInPort;
        port waterOut : RawWaterOutPort;
    }
    part def RapidFilter {
        attribute filtrationRate : Real;   // m/日
        attribute headLoss : Real;         // m
        attribute headLossLimit : Real;    // m
        port waterIn : RawWaterInPort;
        port waterOut : RawWaterOutPort;
    }
    part def ChlorineInjector {
        attribute injectionRate : Real;    // mg/L
        port command : CommandInPort;
    }
    part def ClearWaterReservoir {
        attribute volume : Real;           // m3
        port treatedOut : TreatedWaterOutPort;
    }
    part def TurbidityMeter {
        attribute turbidityLimit : Real;   // 度
        port measurement : MeasurementOutPort;
    }
    part def ChlorineMeter {
        port measurement : MeasurementOutPort;
    }
    part def CentralMonitor {
        port turbidityIn : MeasurementInPort;
        port chlorineIn : MeasurementInPort;
        port pumpCommand : CommandOutPort;
        port injectorCommand : CommandOutPort;
        port operatorPort : ConsoleOperatorPort;
    }
    part def River {
        port rawOut : RawWaterOutPort;
    }
    part def DistributionNetwork {
        port waterIn : TreatedWaterInPort;
    }
    part def Operator {
        port consolePort : OperatorConsolePort;
    }
}
