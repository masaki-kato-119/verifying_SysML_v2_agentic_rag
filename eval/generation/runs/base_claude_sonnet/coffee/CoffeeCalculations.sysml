package CoffeeCalculations {
    import ScalarValues::*;

    // Preheat time [s] = m * c * (Ttarget - Tstart) / P
    // m = waterVolumeL * density (1 kg/L), c = 4186 J/(kg K)
    calc def PreheatTime {
        in heaterPowerW : Real;
        in waterVolumeL : Real;
        in startTempC : Real;
        in targetTempC : Real;
        return preheatSeconds : Real =
            waterVolumeL * 1.0 * 4186.0 * (targetTempC - startTempC) / heaterPowerW;
    }

    // Example: 0.25 L from 20 C to 93 C with a 1400 W heater
    calc examplePreheat : PreheatTime {
        in :>> heaterPowerW = 1400.0;
        in :>> waterVolumeL = 0.25;
        in :>> startTempC = 20.0;
        in :>> targetTempC = 93.0;
    }
}
