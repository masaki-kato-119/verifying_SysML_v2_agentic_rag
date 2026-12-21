package BikeRequirements {
    private import ScalarValues::*;
    private import BikeStructure::*;

    requirement def AssistSpeedLimitRequirement {
        attribute maximumAssistSpeed_kmh : Real = 24;
        require constraint {
            maximumAssistSpeed_kmh == 24
        }
    }

    requirement def BicycleMassRequirement {
        attribute maximumMass_kg : Real = 25;
        require constraint {
            totalMass_kg <= maximumMass_kg
        }
    }

    requirement def MinimumRangeRequirement {
        attribute minimumRange_km : Real = 60;
        require constraint {
            range_km >= minimumRange_km
        }
    }

    requirement assistSpeedLimit : AssistSpeedLimitRequirement;
    requirement bicycleMassLimit : BicycleMassRequirement;
    requirement minimumRange : MinimumRangeRequirement;

    satisfy assistSpeedLimit by ElectricBicycle;
    satisfy bicycleMassLimit by ElectricBicycle;
    satisfy minimumRange by ElectricBicycle;

    verification def RangeVerification {
        subject bicycle : ElectricBicycle;
        objective {
            bicycle.range_km >= 60
        }
    }

    verify minimumRange by RangeVerification;
}
