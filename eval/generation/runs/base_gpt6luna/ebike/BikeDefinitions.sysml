package BikeDefinitions {
    private import ScalarValues::*;

    item def TorqueMeasurement {
        attribute value_Nm : Real;
    }

    item def SpeedMeasurement {
        attribute value_kmh : Real;
    }

    item def MotorCommand {
        attribute power_W : Real;
        attribute assistRatio : Real;
    }

    item def BatterySupply {
        attribute voltage_V : Real;
        attribute current_A : Real;
    }

    item def DisplayData {
        attribute remainingCapacity_Wh : Real;
        attribute speed_kmh : Real;
    }

    item def UserOperation {
        attribute assistEnabled : Boolean;
        attribute assistLevel : Real;
    }

    port def TorqueSensorPort {
        out item measurement : TorqueMeasurement;
    }

    port def ControllerTorqueInputPort {
        in item measurement : TorqueMeasurement;
    }

    port def SpeedSensorPort {
        out item measurement : SpeedMeasurement;
    }

    port def ControllerSpeedInputPort {
        in item measurement : SpeedMeasurement;
    }

    port def ControllerMotorOutputPort {
        out item command : MotorCommand;
    }

    port def MotorInputPort {
        in item command : MotorCommand;
    }

    port def ChargerOutputPort {
        out item supply : BatterySupply;
    }

    port def BatteryChargeInputPort {
        in item supply : BatterySupply;
    }

    port def DisplayPort {
        in item displayData : DisplayData;
        out item userOperation : UserOperation;
    }

    port def ControllerDisplayPort {
        out item displayData : DisplayData;
        in item userOperation : UserOperation;
    }

    interface def TorqueMeasurementInterface {
        end sensor : TorqueSensorPort;
        end controller : ControllerTorqueInputPort;
    }

    interface def SpeedMeasurementInterface {
        end sensor : SpeedSensorPort;
        end controller : ControllerSpeedInputPort;
    }

    interface def MotorCommandInterface {
        end controller : ControllerMotorOutputPort;
        end motor : MotorInputPort;
    }

    interface def ChargingInterface {
        end charger : ChargerOutputPort;
        end battery : BatteryChargeInputPort;
    }

    interface def DisplayControlInterface {
        end display : DisplayPort;
        end controller : ControllerDisplayPort;
    }
}
