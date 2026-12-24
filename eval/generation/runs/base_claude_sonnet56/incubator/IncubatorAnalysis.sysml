package IncubatorAnalysis {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    calc def PreheatTime {
        in heatCapacity : HeatCapacityValue;
        in initialTemperature : ThermodynamicTemperatureValue;
        in targetTemperature : ThermodynamicTemperatureValue;
        in heaterPower : PowerValue;
        in efficiency : Real;
        return preheatDuration : DurationValue =
            heatCapacity * (targetTemperature - initialTemperature) / (heaterPower * efficiency);
    }

    attribute nominalPreheatTime : DurationValue = PreheatTime(
        heatCapacity = 20000.0 [SI::J / SI::K],
        initialTemperature = 24.0 [SI::'°C'],
        targetTemperature = 34.0 [SI::'°C'],
        heaterPower = 300.0 [SI::W],
        efficiency = 0.6
    );
}
