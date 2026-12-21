package VacuumCalculation {
    private import ScalarValues::*;

    calc def CleaningTimeCalculation {
        in batteryCapacity_mAh : Real;
        in averageCurrent_mA : Real;
        return cleaningTime_min : Real =
            batteryCapacity_mAh / averageCurrent_mA * 60.0;
    }

    // 5200 mAh / 1800 mA = 2.888... hours = approximately 173.3 minutes.
    calc exampleCleaningTime : CleaningTimeCalculation {
        in batteryCapacity_mAh = 5200.0;
        in averageCurrent_mA = 1800.0;
    }
}
