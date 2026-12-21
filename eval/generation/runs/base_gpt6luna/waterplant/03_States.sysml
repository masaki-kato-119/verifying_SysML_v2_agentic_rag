package States {
    state def PlantOperatingStates {
        attribute filterHeadloss : Real;       // ろ過池の損失水頭
        attribute maxFilterHeadloss : Real;    // 損失水頭上限
        attribute rawWaterTurbidityDegree : Real;
        attribute maxRawWaterTurbidityDegree : Real;

        state NormalOperation;
        state Backwashing;
        state HighTurbidityOperation;
        state Stopped;
        state Fault;

        transition startNormal first Stopped then NormalOperation;
        transition headlossReached first NormalOperation then Backwashing
            if filterHeadloss >= maxFilterHeadloss;
        transition backwashComplete first Backwashing then NormalOperation;
        transition highTurbidity first NormalOperation then HighTurbidityOperation
            if rawWaterTurbidityDegree > maxRawWaterTurbidityDegree;
        transition turbidityRecovered first HighTurbidityOperation then NormalOperation
            if rawWaterTurbidityDegree <= maxRawWaterTurbidityDegree;
        transition stopFromNormal first NormalOperation then Stopped;
        transition stopFromBackwash first Backwashing then Stopped;
        transition stopFromHighTurbidity first HighTurbidityOperation then Stopped;
        transition faultFromNormal first NormalOperation then Fault;
        transition faultFromBackwash first Backwashing then Fault;
        transition faultFromHighTurbidity first HighTurbidityOperation then Fault;
        transition resetFromFault first Fault then Stopped;
    }
}
