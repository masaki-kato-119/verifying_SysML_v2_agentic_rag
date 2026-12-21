package WindTurbineCalculations {
    private import ScalarValues::*;

    calc def CalculateAerodynamicPower {
        in attribute airDensity_kg_per_m3 : Real;
        in attribute sweptArea_m2 : Real;
        in attribute windSpeed_mps : Real;
        in attribute powerCoefficient : Real;

        return aerodynamicPower_W : Real =
            0.5 * airDensity_kg_per_m3 * sweptArea_m2 *
            windSpeed_mps * windSpeed_mps * windSpeed_mps *
            powerCoefficient;
    }
}
