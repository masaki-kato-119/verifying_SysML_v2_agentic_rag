package EvCalculations {
    private import ScalarValues::*;
    private import ISQ::*;

    calc def ChargingTime {
        in batteryCapacity : EnergyValue;
        in currentSocPercent : Real;
        in targetSocPercent : Real;
        in outputPower : PowerValue;
        return chargingTime : DurationValue =
            batteryCapacity * ((targetSocPercent - currentSocPercent) / 100.0) / outputPower;
    }
}
