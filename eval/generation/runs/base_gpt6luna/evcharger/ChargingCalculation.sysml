package ChargingCalculation {
    import ScalarValues::*;

    calc def EstimateChargingTime {
        in batteryCapacity_kWh : Real;
        in currentSOC_pct : Real;
        in targetSOC_pct : Real;
        in chargingPower_kW : Real;
        return chargingTime_h : Real =
            batteryCapacity_kWh * (targetSOC_pct - currentSOC_pct) / 100.0
            / chargingPower_kW;
    }
}
