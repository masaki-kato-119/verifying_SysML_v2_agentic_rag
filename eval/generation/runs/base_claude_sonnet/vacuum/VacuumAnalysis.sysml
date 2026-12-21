package VacuumAnalysis {
    import ScalarValues::*;
    import VacuumDefinitions::*;

    calc def CleaningTimeCalc {
        in capacityMah : ScalarValues::Real;
        in currentMa : ScalarValues::Real;
        return runtimeMinutes : ScalarValues::Real = capacityMah / currentMa * 60.0;
    }

    calc cleaningTime : CleaningTimeCalc {
        in capacityMah = 5200.0;
        in currentMa = 3000.0;
    }
}
