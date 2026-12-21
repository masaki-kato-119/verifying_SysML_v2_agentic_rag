package PumpDefinitions {
    private import ScalarValues::*;

    port def NurseControlPort {
        out attribute requestedRate_mL_per_h : Real;
        out attribute targetVolume_mL : Real;
        in attribute displayedRate_mL_per_h : Real;
        in attribute displayedVolume_mL : Real;
        in attribute displayedStatus : String;
    }

    port def PumpOperatorPort {
        in attribute requestedRate_mL_per_h : Real;
        in attribute targetVolume_mL : Real;
        out attribute displayedRate_mL_per_h : Real;
        out attribute displayedVolume_mL : Real;
        out attribute displayedStatus : String;
    }

    port def OperatorUiPort {
        in attribute requestedRate_mL_per_h : Real;
        in attribute targetVolume_mL : Real;
        out attribute displayedRate_mL_per_h : Real;
        out attribute displayedVolume_mL : Real;
        out attribute displayedStatus : String;
    }

    port def ControllerUiPort {
        out attribute requestedRate_mL_per_h : Real;
        out attribute targetVolume_mL : Real;
        in attribute displayedRate_mL_per_h : Real;
        in attribute displayedVolume_mL : Real;
        in attribute displayedStatus : String;
    }

    port def MotorCommandPort {
        in attribute motorSpeedCommand : Real;
    }

    port def ControllerMotorPort {
        out attribute motorSpeedCommand : Real;
    }

    port def DetectionPort {
        out attribute detected : Boolean;
    }

    port def ControllerDetectionPort {
        in attribute detected : Boolean;
    }

    port def NetworkRecordPort {
        out attribute recordedVolume_mL : Real;
        out attribute recordedRate_mL_per_h : Real;
    }

    port def ControllerNetworkPort {
        in attribute recordedVolume_mL : Real;
        in attribute recordedRate_mL_per_h : Real;
    }

    interface def OperatorInterface {
        end nurse : NurseControlPort;
        end pump : PumpOperatorPort;
    }

    interface def UiControllerInterface {
        end ui : OperatorUiPort;
        end controller : ControllerUiPort;
    }

    interface def MotorCommandInterface {
        end controller : ControllerMotorPort;
        end motor : MotorCommandPort;
    }

    interface def SensorControllerInterface {
        end sensor : DetectionPort;
        end controller : ControllerDetectionPort;
    }

    interface def NetworkRecordInterface {
        end controller : ControllerNetworkPort;
        end network : NetworkRecordPort;
    }

    part def PumpMechanism {
        attribute flowRangeMin_mL_per_h : Real;
        attribute flowRangeMax_mL_per_h : Real;
        attribute flowAccuracy_percent : Real;
    }

    part def Motor {
        port controlPort : MotorCommandPort;
    }

    part def BubbleSensor {
        port detectionPort : DetectionPort;
    }

    part def OcclusionSensor {
        port detectionPort : DetectionPort;
    }

    part def Controller {
        port uiPort : ControllerUiPort;
        port motorPort : ControllerMotorPort;
        port bubbleSensorPort : ControllerDetectionPort;
        port occlusionSensorPort : ControllerDetectionPort;
        port networkPort : ControllerNetworkPort;
    }

    part def DisplayAndOperatorUnit {
        port operatorPort : OperatorUiPort;
    }

    part def Alarm {
        attribute soundLevel_dB : Real;
    }

    part def HospitalNetwork {
        port recordPort : NetworkRecordPort;
    }

    part def Nurse {
        port controlPort : NurseControlPort;
    }
}
