package PumpStructure {
    private import ScalarValues::*;
    private import PumpDefinitions::*;
    private import PumpBehavior::*;
    private import PumpStates::*;

    part def InfusionPump {
        attribute flowRangeMin_mL_per_h : Real;
        attribute flowRangeMax_mL_per_h : Real;
        attribute flowAccuracy_percent : Real;
        attribute batteryOperatingTime_h : Real;
        attribute mass_kg : Real;
        attribute alarmSoundLevel_dB : Real;

        part mechanism : PumpMechanism;
        part motor : Motor;
        part bubbleSensor : BubbleSensor;
        part occlusionSensor : OcclusionSensor;
        part controller : Controller;
        part operatorUnit : DisplayAndOperatorUnit;
        part alarm : Alarm;

        port operatorLink : PumpOperatorPort;
        port networkLink : ControllerNetworkPort;

        state pumpLifecycle : PumpStateMachine;

        perform infusion : Infuse;

        interface operatorUiConnection : UiControllerInterface
            connect operatorUnit.operatorPort to controller.uiPort;

        interface motorCommandConnection : MotorCommandInterface
            connect controller.motorPort to motor.controlPort;

        interface bubbleDetectionConnection : SensorControllerInterface
            connect bubbleSensor.detectionPort to controller.bubbleSensorPort;

        interface occlusionDetectionConnection : SensorControllerInterface
            connect occlusionSensor.detectionPort to controller.occlusionSensorPort;
    }

    part def InfusionSystem {
        part pump : InfusionPump;
        part nurse : Nurse;
        part hospitalNetwork : HospitalNetwork;

        interface nursePumpConnection : OperatorInterface
            connect nurse.controlPort to pump.operatorLink;

        interface pumpNetworkConnection : NetworkRecordInterface
            connect pump.networkLink to hospitalNetwork.recordPort;
    }
}
