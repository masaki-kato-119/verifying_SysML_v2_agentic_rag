package Definitions {
    item def Water {
        attribute turbidityDegree : Real;       // 度
        attribute residualChlorineMgPerL : Real; // mg/L
    }

    item def Measurement {
        attribute value : Real;
    }

    item def OperationCommand;
    item def OperatorAction;
    item def Alarm;

    part def River;
    part def DistributionNetwork;
    part def Operator;

    port def RiverWaterPort {
        out item water : Water;
    }

    port def IntakeWaterPort {
        in item water : Water;
    }

    port def MeasurementOutputPort {
        out item measurement : Measurement;
    }

    port def MeasurementInputPort {
        in item measurement : Measurement;
    }

    port def CommandOutputPort {
        out item command : OperationCommand;
    }

    port def CommandInputPort {
        in item command : OperationCommand;
    }

    port def OperatorActionOutputPort {
        out item action : OperatorAction;
    }

    port def OperatorActionInputPort {
        in item action : OperatorAction;
    }

    port def AlarmOutputPort {
        out item alarm : Alarm;
    }

    port def AlarmInputPort {
        in item alarm : Alarm;
    }

    port def TreatedWaterOutputPort {
        out item water : Water;
    }

    port def TreatedWaterInputPort {
        in item water : Water;
    }

    interface def RawWaterInterface {
        end source : RiverWaterPort;
        end sink : IntakeWaterPort;
        flow of Water from source.water to sink.water;
    }

    interface def MeasurementInterface {
        end source : MeasurementOutputPort;
        end sink : MeasurementInputPort;
        flow of Measurement from source.measurement to sink.measurement;
    }

    interface def OperationCommandInterface {
        end source : CommandOutputPort;
        end sink : CommandInputPort;
        flow of OperationCommand from source.command to sink.command;
    }

    interface def OperatorActionInterface {
        end source : OperatorActionOutputPort;
        end sink : OperatorActionInputPort;
        flow of OperatorAction from source.action to sink.action;
    }

    interface def AlarmInterface {
        end source : AlarmOutputPort;
        end sink : AlarmInputPort;
        flow of Alarm from source.alarm to sink.alarm;
    }

    interface def TreatedWaterInterface {
        end source : TreatedWaterOutputPort;
        end sink : TreatedWaterInputPort;
        flow of Water from source.water to sink.water;
    }
}
