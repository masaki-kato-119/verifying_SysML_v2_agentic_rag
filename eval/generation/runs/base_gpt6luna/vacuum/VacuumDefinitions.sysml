package VacuumDefinitions {
    private import ScalarValues::*;

    item def Measurement {
        attribute value : Real;
    }

    item def ActuatorCommand {
        attribute level : Real;
    }

    item def UserCommand {
        attribute commandCode : Integer;
    }

    item def StatusNotification {
        attribute statusCode : Integer;
    }

    item def PowerSupply {
        attribute voltage_V : Real;
        attribute current_A : Real;
    }

    port def MeasurementOutputPort {
        out item measurement : Measurement;
    }

    port def MeasurementInputPort {
        in item measurement : Measurement;
    }

    port def ActuatorCommandOutputPort {
        out item command : ActuatorCommand;
    }

    port def ActuatorCommandInputPort {
        in item command : ActuatorCommand;
    }

    port def AppCommandOutputPort {
        out item command : UserCommand;
    }

    port def AppCommandInputPort {
        in item command : UserCommand;
    }

    port def AppStatusOutputPort {
        out item status : StatusNotification;
    }

    port def AppStatusInputPort {
        in item status : StatusNotification;
    }

    port def DockPowerOutputPort {
        out item power : PowerSupply;
    }

    port def BatteryPowerInputPort {
        in item power : PowerSupply;
    }

    interface def SensorDataInterface {
        end sensor : MeasurementOutputPort;
        end controller : MeasurementInputPort;
    }

    interface def ActuatorCommandInterface {
        end controller : ActuatorCommandOutputPort;
        end actuator : ActuatorCommandInputPort;
    }

    interface def AppCommandInterface {
        end app : AppCommandOutputPort;
        end controller : AppCommandInputPort;
    }

    interface def AppStatusInterface {
        end controller : AppStatusOutputPort;
        end app : AppStatusInputPort;
    }

    interface def DockPowerInterface {
        end dock : DockPowerOutputPort;
        end battery : BatteryPowerInputPort;
    }
}
