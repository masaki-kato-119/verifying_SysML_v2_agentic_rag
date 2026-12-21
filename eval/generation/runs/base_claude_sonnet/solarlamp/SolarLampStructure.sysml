package SolarLampStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    attribute def PowerW :> Real;
    attribute def CapacityWh :> Real;

    port def PowerOutPort {
        out attribute power : ISQ::PowerValue;
    }

    port def DetectionOutPort {
        out attribute detected : Boolean;
    }

    interface def PowerInterface {
        end supplier : PowerOutPort;
        end consumer : ~PowerOutPort;
    }

    interface def DetectionInterface {
        end sensor : DetectionOutPort;
        end consumer : ~DetectionOutPort;
    }

    part def SolarPanel {
        attribute outputPower : ISQ::PowerValue;
        port powerOut : PowerOutPort;
    }

    part def ChargeController {
        port powerIn : ~PowerOutPort;
        port illuminanceIn : ~DetectionOutPort;
        port motionIn : ~DetectionOutPort;
    }

    part def Battery {
        attribute capacity : ISQ::EnergyValue;
    }

    part def LedLamp {
        attribute consumption : ISQ::PowerValue;
    }

    part def IlluminanceSensor {
        port detectionOut : DetectionOutPort;
    }

    part def MotionSensor {
        port detectionOut : DetectionOutPort;
    }

    part def StreetLight {
        part panel : SolarPanel;
        part controller : ChargeController;
        part battery : Battery;
        part lamp : LedLamp;
        part illuminanceSensor : IlluminanceSensor;
        part motionSensor : MotionSensor;

        interface panelToController : PowerInterface
            connect supplier ::> panel.powerOut to consumer ::> controller.powerIn;
        interface illuminanceToController : DetectionInterface
            connect sensor ::> illuminanceSensor.detectionOut to consumer ::> controller.illuminanceIn;
        interface motionToController : DetectionInterface
            connect sensor ::> motionSensor.detectionOut to consumer ::> controller.motionIn;
    }
}
