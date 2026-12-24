package WaterDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def Water;
    item def Measurement {
        attribute reading : Real;
    }
    item def RunCommand;
    item def OperatorAction;
    item def Alarm;
    item def StartSignal;
    item def StopSignal;
    item def FaultSignal;
    item def RecoverySignal;
    item def BackwashComplete;

    port def WaterPort {
        out item water : Water;
    }
    port def MeasurePort {
        out item measurement : Measurement;
    }
    port def CommandPort {
        out item command : RunCommand;
    }
    port def OperationPort {
        in item operation : OperatorAction;
        out item alarm : Alarm;
    }

    interface def WaterInterface {
        end source : WaterPort;
        end sink : ~WaterPort;
        flow source.water to sink.water;
    }
    interface def MeasureInterface {
        end instrument : MeasurePort;
        end monitor : ~MeasurePort;
        flow instrument.measurement to monitor.measurement;
    }
    interface def CommandInterface {
        end controller : CommandPort;
        end actuator : ~CommandPort;
        flow controller.command to actuator.command;
    }
    interface def OperationInterface {
        end panelSide : OperationPort;
        end operatorSide : ~OperationPort;
        flow operatorSide.operation to panelSide.operation;
        flow panelSide.alarm to operatorSide.alarm;
    }

    calc def FilterArea {
        doc /* 必要なろ過面積 = 処理能力 / ろ過速度 */
        in capacity : VolumeFlowRateValue;
        in filtrationRate : SpeedValue;
        return : AreaValue = capacity / filtrationRate;
    }
}
