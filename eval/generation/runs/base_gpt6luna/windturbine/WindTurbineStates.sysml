package WindTurbineStates {
    private import ScalarValues::*;

    state def TurbineOperation {
        attribute windSpeed_mps : Real;
        attribute ratedWindSpeed_mps : Real;
        attribute cutOutWindSpeed_mps : Real;

        state stopped;
        state starting;
        state partialLoad;
        state ratedOperation;
        state highWindStop;

        transition beginStartup first stopped then starting;
        transition startupComplete first starting then partialLoad;

        transition partialLoadToRated first partialLoad then ratedOperation
            if windSpeed_mps >= ratedWindSpeed_mps;

        transition ratedToPartialLoad first ratedOperation then partialLoad
            if windSpeed_mps < ratedWindSpeed_mps;

        transition partialLoadToHighWindStop first partialLoad then highWindStop
            if windSpeed_mps > cutOutWindSpeed_mps;

        transition ratedToHighWindStop first ratedOperation then highWindStop
            if windSpeed_mps > cutOutWindSpeed_mps;

        transition startingToHighWindStop first starting then highWindStop
            if windSpeed_mps > cutOutWindSpeed_mps;

        transition stopFromPartialLoad first partialLoad then stopped;
        transition stopFromRated first ratedOperation then stopped;
        transition restartFromHighWind first highWindStop then starting
            if windSpeed_mps <= cutOutWindSpeed_mps;
    }
}
