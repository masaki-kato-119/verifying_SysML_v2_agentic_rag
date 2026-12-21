package IncubatorAnalysis {
    private import ScalarValues::*;

    attribute def ThermalCapacityJoulePerCelsius :> Real;
    attribute def TemperatureDifferenceCelsius :> Real;
    attribute def HeaterPowerWatt :> Real;
    attribute def TimeSeconds :> Real;

    calc def PreheatTimeCalculation {
        in attribute thermalCapacity : ThermalCapacityJoulePerCelsius;
        in attribute temperatureDifference : TemperatureDifferenceCelsius;
        in attribute heaterPower : HeaterPowerWatt;

        return preheatTime : TimeSeconds =
            (thermalCapacity * temperatureDifference) / heaterPower;
    }
}
