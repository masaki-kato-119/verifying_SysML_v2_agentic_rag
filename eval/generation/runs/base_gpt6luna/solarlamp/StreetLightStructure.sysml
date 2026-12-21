package StreetLightStructure {
    private import ScalarValues::*;

    item def PowerSignal {
        attribute value_W: Real;
    }

    item def DetectionSignal {
        attribute detected: Boolean;
        attribute illuminance_lux: Real;
    }

    port def PowerOutputPort {
        out item power: PowerSignal;
    }

    port def PowerInputPort {
        in item power: PowerSignal;
    }

    port def DetectionOutputPort {
        out item detection: DetectionSignal;
    }

    port def DetectionInputPort {
        in item detection: DetectionSignal;
    }

    interface def PowerInterface {
        end producer: PowerOutputPort;
        end consumer: PowerInputPort;
        flow of PowerSignal from producer to consumer;
    }

    interface def DetectionInterface {
        end sensor: DetectionOutputPort;
        end controller: DetectionInputPort;
        flow of DetectionSignal from sensor to controller;
    }

    part def SolarPanel {
        attribute outputPower_W: Real;
        port powerOut: PowerOutputPort;
    }

    part def ChargeController {
        port panelPowerIn: PowerInputPort;
        port illuminanceIn: DetectionInputPort;
        port motionIn: DetectionInputPort;
    }

    part def Battery {
        attribute capacity_Wh: Real;
    }

    part def LEDLuminaire {
        attribute powerConsumption_W: Real;
    }

    part def IlluminanceSensor {
        port detectionOut: DetectionOutputPort;
    }

    part def MotionSensor {
        port detectionOut: DetectionOutputPort;
    }

    part def StreetLight {
        part solarPanel: SolarPanel;
        part chargeController: ChargeController;
        part battery: Battery;
        part ledLuminaire: LEDLuminaire;
        part illuminanceSensor: IlluminanceSensor;
        part motionSensor: MotionSensor;

        interface panelPowerConnection: PowerInterface
            connect solarPanel.powerOut to chargeController.panelPowerIn;

        interface illuminanceDetectionConnection: DetectionInterface
            connect illuminanceSensor.detectionOut to chargeController.illuminanceIn;

        interface motionDetectionConnection: DetectionInterface
            connect motionSensor.detectionOut to chargeController.motionIn;
    }
}
