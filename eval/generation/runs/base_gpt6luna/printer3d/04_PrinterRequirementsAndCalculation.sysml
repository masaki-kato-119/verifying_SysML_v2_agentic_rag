package PrinterRequirementsAndCalculation {
    private import ScalarValues::*;
    private import PrinterDefinitions::*;
    private import PrinterStructure::*;

    requirement def NozzleTemperatureRequirement {
        attribute id : String = "REQ-001";
        subject printer : Printer;
        attribute targetTemperature_degC : Real;
        attribute measuredTemperature_degC : Real;

        require constraint nozzleTemperatureTolerance {
            measuredTemperature_degC >= targetTemperature_degC - 3.0 and
            measuredTemperature_degC <= targetTemperature_degC + 3.0
        }
    }

    requirement def HeatingTimeRequirement {
        attribute id : String = "REQ-002";
        subject printer : Printer;
        attribute heatingTime_min : Real;

        require constraint heatingTimeLimit {
            heatingTime_min <= 5.0
        }
    }

    requirement def LayerPitchRequirement {
        attribute id : String = "REQ-003";
        subject printer : Printer;
        attribute layerPitch_mm : Real;

        require constraint layerPitchRange {
            layerPitch_mm >= 0.1 and layerPitch_mm <= 0.3
        }
    }

    verification def NozzleTemperatureVerification {
        subject printer : Printer;
        attribute targetTemperature_degC : Real;
        attribute measuredTemperature_degC : Real;

        objective {
            measuredTemperature_degC >= targetTemperature_degC - 3.0 and
            measuredTemperature_degC <= targetTemperature_degC + 3.0
        }
    }

    calc def PrintTimeEstimate {
        in attribute buildVolume_mm3 : Real;
        in attribute extrusionRate_mm3_per_s : Real;
        out attribute estimatedTime_s : Real =
            buildVolume_mm3 / extrusionRate_mm3_per_s;
    }

    part def PrinterVerificationContext {
        part printer : Printer;

        requirement nozzleTemperature : NozzleTemperatureRequirement;
        requirement heatingTime : HeatingTimeRequirement;
        requirement layerPitch : LayerPitchRequirement;
        verification nozzleTemperatureTest : NozzleTemperatureVerification;

        satisfy nozzleTemperature by printer;
        satisfy heatingTime by printer;
        satisfy layerPitch by printer;
        verify nozzleTemperature by nozzleTemperatureTest;

        calc printTime : PrintTimeEstimate;
    }
}
