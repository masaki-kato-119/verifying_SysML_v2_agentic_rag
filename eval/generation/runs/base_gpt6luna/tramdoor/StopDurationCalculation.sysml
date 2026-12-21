package StopDurationCalculation {
    import ScalarValues::*;

    calc def PassengerStopDuration {
        in attribute passengerCount : Real;
        in attribute secondsPerPassenger : Real;
        in attribute doorCount : Real;
        out attribute stopDuration_s : Real;

        return (passengerCount * secondsPerPassenger) / doorCount;
    }
}
