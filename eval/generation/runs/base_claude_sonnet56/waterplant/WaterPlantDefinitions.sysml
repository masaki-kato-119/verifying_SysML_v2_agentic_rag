package WaterPlantDefinitions {
    private import ScalarValues::*;

    doc /* 浄水設備で流れるもの、ポート、インタフェースの定義 */

    item def RawWater {
        attribute turbidity : Real; // 度
    }
    item def FlocculatedWater;
    item def FilteredWater;
    item def CleanWater {
        attribute turbidity : Real;        // 度
        attribute residualChlorine : Real; // mg/L
    }

    item def Measurement {
        attribute value : Real;
    }
    item def OperationCommand {
        attribute setpoint : Real;
    }
    item def OperatorInput;
    item def Alarm {
        attribute message : String;
    }

    port def RawWaterPort {
        out item water : RawWater;
    }
    port def CleanWaterPort {
        out item water : CleanWater;
    }
    port def MeasurementPort {
        out item measurement : Measurement;
    }
    port def CommandPort {
        out item command : OperationCommand;
    }
    port def OperationPort {
        in item input : OperatorInput;
        out item alarm : Alarm;
    }

    interface def RawWaterInterface {
        end port source : RawWaterPort;
        end port intake : ~RawWaterPort;
        flow of RawWater from source.water to intake.water;
    }
    interface def MeasurementInterface {
        end port instrument : MeasurementPort;
        end port monitor : ~MeasurementPort;
        flow of Measurement from instrument.measurement to monitor.measurement;
    }
    interface def CommandInterface {
        end port controller : CommandPort;
        end port actuator : ~CommandPort;
        flow of OperationCommand from controller.command to actuator.command;
    }
    interface def WaterSupplyInterface {
        end port supplier : CleanWaterPort;
        end port network : ~CleanWaterPort;
        flow of CleanWater from supplier.water to network.water;
    }
    interface def OperationInterface {
        end port panel : OperationPort;
        end port operator : ~OperationPort;
        flow of Alarm from panel.alarm to operator.alarm;
        flow of OperatorInput from operator.input to panel.input;
    }
}
