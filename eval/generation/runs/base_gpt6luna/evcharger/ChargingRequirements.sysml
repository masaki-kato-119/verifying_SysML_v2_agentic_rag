package ChargingRequirements {
    import ScalarValues::*;
    import ChargingDomain::*;
    import ChargingStructure::*;

    requirement def MaximumOutputRequirement {
        subject station : ChargingStation;
        require constraint maximumOutputAtLeast90kW {
            station.converter.maxOutput_kW >= 90.0
        }
    }

    requirement def InsulationDetectionRequirement {
        subject station : ChargingStation;
        require constraint detectAndStopWithinOneSecond {
            station.insulationMonitor.detectionTime_s <= 1.0
        }
    }

    requirement def ConversionEfficiencyRequirement {
        subject station : ChargingStation;
        require constraint efficiencyAtLeast94Percent {
            station.converter.conversionEfficiency_pct >= 94.0
        }
    }

    verification def InsulationResponseVerification {
        subject station : ChargingStation;
        attribute maximumAllowedDetectionTime_s : Real = 1.0;
    }

    part def ChargingAcceptanceModel {
        requirement <'REQ-001'> maximumOutput : MaximumOutputRequirement;
        requirement <'REQ-002'> insulationDetection : InsulationDetectionRequirement;
        requirement <'REQ-003'> conversionEfficiency : ConversionEfficiencyRequirement;
        verification <'VER-002'> insulationVerification : InsulationResponseVerification;

        part station : ChargingStation {
            satisfy maximumOutput;
            satisfy insulationDetection;
            satisfy conversionEfficiency;
        }

        verify insulationDetection by insulationVerification;
    }
}
