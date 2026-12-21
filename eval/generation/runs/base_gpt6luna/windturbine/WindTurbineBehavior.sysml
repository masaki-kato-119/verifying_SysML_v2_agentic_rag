package WindTurbineBehavior {
    private import ScalarValues::*;

    action def MeasureWind {
        in attribute windSpeedInput_mps : Real;
        out attribute measuredWindSpeed_mps : Real;
    }

    action def DetermineTargetPower {
        in attribute windSpeed_mps : Real;
        in attribute ratedPower_MW : Real;
        in attribute powerLimit_MW : Real;
        out attribute targetPower_MW : Real;
    }

    action def CalculatePitchAngle {
        in attribute windSpeed_mps : Real;
        in attribute targetPower_MW : Real;
        in attribute minimumPitchAngle_deg : Real;
        in attribute maximumPitchAngle_deg : Real;
        out attribute pitchAngle_deg : Real;
    }

    action def DriveBlades {
        in attribute pitchAngle_deg : Real;
        out attribute commandedPitchAngle_deg : Real;
    }

    action def AdjustOutput {
        in attribute windSpeed_mps : Real;
        in attribute ratedPower_MW : Real;
        in attribute powerLimit_MW : Real;
        in attribute minimumPitchAngle_deg : Real;
        in attribute maximumPitchAngle_deg : Real;
        out attribute commandedPitchAngle_deg : Real;

        action measureWind : MeasureWind;
        action determineTarget : DetermineTargetPower;
        action calculatePitch : CalculatePitchAngle;
        action driveBlades : DriveBlades;

        flow windSpeed_mps to measureWind.windSpeedInput_mps;
        flow measureWind.measuredWindSpeed_mps to determineTarget.windSpeed_mps;
        flow ratedPower_MW to determineTarget.ratedPower_MW;
        flow powerLimit_MW to determineTarget.powerLimit_MW;
        flow determineTarget.targetPower_MW to calculatePitch.targetPower_MW;
        flow measureWind.measuredWindSpeed_mps to calculatePitch.windSpeed_mps;
        flow minimumPitchAngle_deg to calculatePitch.minimumPitchAngle_deg;
        flow maximumPitchAngle_deg to calculatePitch.maximumPitchAngle_deg;
        flow calculatePitch.pitchAngle_deg to driveBlades.pitchAngle_deg;
        flow driveBlades.commandedPitchAngle_deg to commandedPitchAngle_deg;
    }
}
