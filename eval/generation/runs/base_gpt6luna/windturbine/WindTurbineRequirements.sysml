package WindTurbineRequirements {
    private import ScalarValues::*;
    private import WindTurbineStructure::*;

    requirement def FeatheringAtCutOut {
        attribute id : String = "WT-REQ-001";
        subject turbine : WindTurbine;

        require constraint featherWithinTenSeconds {
            turbine.cutOutWindSpeed_mps == 25.0;
            featheringTime_s <= 10.0;
        }

        attribute featheringTime_s : Real;
    }

    requirement def RatedPowerTolerance {
        attribute id : String = "WT-REQ-002";
        subject turbine : WindTurbine;

        require constraint maintainRatedPowerWithinFivePercent {
            absolutePowerError_MW <= 0.05 * turbine.ratedPower_MW;
        }

        attribute absolutePowerError_MW : Real;
    }

    requirement def PitchRateLimit {
        attribute id : String = "WT-REQ-003";
        subject turbine : WindTurbine;

        require constraint limitPitchAngularVelocity {
            pitchAngularVelocity_deg_per_s <= 10.0;
        }

        attribute pitchAngularVelocity_deg_per_s : Real;
    }

    requirement featheringRequirement : FeatheringAtCutOut;
    requirement ratedPowerRequirement : RatedPowerTolerance;
    requirement pitchRateRequirement : PitchRateLimit;

    part turbineUnderRequirements : WindTurbine {
        satisfy featheringRequirement;
        satisfy ratedPowerRequirement;
        satisfy pitchRateRequirement;
    }

    verification def FeatheringVerification {
        subject turbine : WindTurbine;
        attribute measuredFeatheringTime_s : Real;

        objective {
            measuredFeatheringTime_s <= 10.0;
        }
    }

    verify requirement featheringRequirement by featheringVerification;
}
