package BikeStructure {
    private import ScalarValues::*;
    private import BikeDefinitions::*;
    private import BikeBehavior::*;
    private import BikeStates::*;

    part def Frame {
        attribute mass_kg : Real;
    }

    part def Motor {
        attribute mass_kg : Real;
        attribute ratedPower_W : Real;
        port input : MotorInputPort;
    }

    part def Battery {
        attribute mass_kg : Real;
        attribute capacity_Wh : Real;
        attribute ratedVoltage_V : Real;
        port chargeInput : BatteryChargeInputPort;
    }

    part def Controller {
        attribute mass_kg : Real;
        port torqueInput : ControllerTorqueInputPort;
        port speedInput : ControllerSpeedInputPort;
        port motorOutput : ControllerMotorOutputPort;
        port display : ControllerDisplayPort;
    }

    part def TorqueSensor {
        attribute mass_kg : Real;
        port output : TorqueSensorPort;
    }

    part def SpeedSensor {
        attribute mass_kg : Real;
        port output : SpeedSensorPort;
    }

    part def Display {
        attribute mass_kg : Real;
        port connection : DisplayPort;
    }

    part def Rider;
    part def Charger {
        port output : ChargerOutputPort;
    }

    part def ElectricBicycle {
        part frame : Frame;
        part motor : Motor {
            attribute :>> ratedPower_W = 250;
        }
        part battery : Battery {
            attribute :>> capacity_Wh = 500;
            attribute :>> ratedVoltage_V = 36;
        }
        part controller : Controller;
        part torqueSensor : TorqueSensor;
        part speedSensor : SpeedSensor;
        part display : Display;

        part ref rider : Rider;
        part ref charger : Charger;

        attribute motorRatedPower_W : Real = motor.ratedPower_W;
        attribute batteryCapacity_Wh : Real = battery.capacity_Wh;
        attribute batteryRatedVoltage_V : Real = battery.ratedVoltage_V;
        attribute maximumAssistSpeed_kmh : Real = 24;
        attribute totalMass_kg : Real =
            frame.mass_kg + motor.mass_kg + battery.mass_kg +
            controller.mass_kg + torqueSensor.mass_kg +
            speedSensor.mass_kg + display.mass_kg;

        state assistState : AssistStateMachine;

        perform action assistRide : AssistRide;

        interface torqueLink : TorqueMeasurementInterface
            connect torqueSensor.output to controller.torqueInput;
        interface speedLink : SpeedMeasurementInterface
            connect speedSensor.output to controller.speedInput;
        interface motorLink : MotorCommandInterface
            connect controller.motorOutput to motor.input;
        interface chargingLink : ChargingInterface
            connect charger.output to battery.chargeInput;
        interface displayLink : DisplayControlInterface
            connect display.connection to controller.display;
    }
}
