package ParkingCalculation {
    private import ScalarValues::*;

    calc def HourlyExitCapacity {
        in attribute averageExitTimeSeconds : Real;
        in attribute concurrentExitLines : Integer;
        out attribute vehiclesPerHour : Real;

        calc {
            vehiclesPerHour =
                3600.0 / averageExitTimeSeconds * concurrentExitLines;
        }
    }

    calc hourlyExitCapacity : HourlyExitCapacity {
        in averageExitTimeSeconds = 90.0;
        in concurrentExitLines = 2;
        out vehiclesPerHour = 80.0;
    }
}
