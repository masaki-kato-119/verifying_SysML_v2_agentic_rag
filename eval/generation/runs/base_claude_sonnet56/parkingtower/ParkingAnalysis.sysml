package ParkingAnalysis {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import ParkingStructure::*;

    calc def HourlyRetrievalCapacity {
        in averageTime : DurationValue;
        in deviceCount : Natural;
        return vehiclesPerHour : Real = 3600 [s] / averageTime * deviceCount;
    }

    attribute hourlyRetrievalCount : Real = HourlyRetrievalCapacity(
        parkingSystem.tower.averageHandlingTime,
        parkingSystem.tower.simultaneousDeviceCount
    );
}
