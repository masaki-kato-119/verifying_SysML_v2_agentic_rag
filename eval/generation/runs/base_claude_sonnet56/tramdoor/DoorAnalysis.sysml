package DoorAnalysis {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import DoorConfiguration::*;

    calc def StopDwellTime {
        in boardingCount : Natural;
        in alightingCount : Natural;
        in timePerPerson : DurationValue;
        in doorCount : Natural;
        in openingTime : DurationValue;
        in closingTime : DurationValue;
        return dwellTime : DurationValue =
            openingTime + timePerPerson * ((boardingCount + alightingCount) / doorCount) + closingTime;
    }

    calc typicalDwellTime : StopDwellTime {
        in boardingCount = 12;
        in alightingCount = 8;
        in timePerPerson = 2.0 [s];
        in doorCount = tram.doorSystem.doorCount;
        in openingTime = tram.doorSystem.openingTime;
        in closingTime = tram.doorSystem.closingTime;
    }
}
