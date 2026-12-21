package TramDoorCalculation {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // 停留所での停車時間 = 乗降の人数 × 1 人あたりの時間 ÷ ドアの数
    calc def StopDuration {
        in passengerCount : Natural;
        in timePerPassenger : DurationValue;
        in doorCount : Natural;
        return stopTime : DurationValue = passengerCount * timePerPassenger / doorCount;
    }
}
