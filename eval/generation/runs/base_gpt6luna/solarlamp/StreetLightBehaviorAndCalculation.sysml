package StreetLightBehaviorAndCalculation {
    private import ScalarValues::*;
    private import StreetLightStructure::*;

    state def LuminaireStateMachine {
        attribute ambientIlluminance_lux: Real;
        attribute darknessThreshold_lux: Real;
        attribute humanDetected: Boolean;
        attribute fullOnDuration_s: Real;
        attribute elapsedInFull_s: Real;

        state OffDay;
        state Dim;
        state Full;

        transition dusk
            first OffDay
            then Dim
            if ambientIlluminance_lux < darknessThreshold_lux;

        transition detectPerson
            first Dim
            then Full
            if humanDetected;

        transition timeout
            first Full
            then Dim
            if elapsedInFull_s >= fullOnDuration_s;

        transition dawnFromDim
            first Dim
            then OffDay
            if ambientIlluminance_lux >= darknessThreshold_lux;

        transition dawnFromFull
            first Full
            then OffDay
            if ambientIlluminance_lux >= darknessThreshold_lux;
    }

    part def StreetLightAnalysis {
        part streetLight: StreetLight;
        attribute lightingHoursPerDay_h: Real;

        attribute noSunDays: Real =
            streetLight.battery.capacity_Wh /
            (streetLight.ledLuminaire.powerConsumption_W * lightingHoursPerDay_h);
    }
}
