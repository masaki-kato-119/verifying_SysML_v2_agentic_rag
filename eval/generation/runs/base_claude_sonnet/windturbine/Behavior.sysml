package WindTurbineBehavior {
    private import ScalarValues::*;
    private import WindTurbineDefinitions::*;

    action def MeasureWindSpeed {
        out windSpeed : Real;
    }
    action def DetermineTargetPower {
        in windSpeed : Real;
        out targetPower : Real;
    }
    action def ComputePitchAngle {
        in windSpeed : Real;
        in targetPower : Real;
        out pitchAngle : Real;
    }
    action def DrivePitch {
        in pitchAngle : Real;
    }

    // 出力を調整する
    action def AdjustPower {
        in ratedWindSpeed : Real;
        out commandedAngle : Real;

        action measure : MeasureWindSpeed;
        action decide : DetermineTargetPower;
        action compute : ComputePitchAngle;
        action drive : DrivePitch;

        flow from measure.windSpeed to decide.windSpeed;
        flow from measure.windSpeed to compute.windSpeed;
        flow from decide.targetPower to compute.targetPower;
        flow from compute.pitchAngle to drive.pitchAngle;
        flow from compute.pitchAngle to commandedAngle;

        first start;
        then measure;
        then decide;
        then compute;
        then drive;
        then done;
    }

    // 運転の状態機械
    state def OperatingStates {
        attribute windSpeed : Real;
        attribute ratedWindSpeed : Real;
        attribute cutOutWindSpeed : Real;
        attribute startWindSpeed : Real;

        entry; then stopped;

        state stopped;
        state starting;
        state partLoad;
        state rated;
        state highWindShutdown;

        transition stoppedToStarting
            first stopped
            if windSpeed >= startWindSpeed and windSpeed < cutOutWindSpeed
            then starting;
        transition startingToPartLoad
            first starting
            if windSpeed < ratedWindSpeed
            then partLoad;
        transition partLoadToRated
            first partLoad
            if windSpeed >= ratedWindSpeed and windSpeed <= cutOutWindSpeed
            then rated;
        transition ratedToPartLoad
            first rated
            if windSpeed < ratedWindSpeed
            then partLoad;
        transition startingToShutdown
            first starting
            if windSpeed > cutOutWindSpeed
            then highWindShutdown;
        transition partLoadToShutdown
            first partLoad
            if windSpeed > cutOutWindSpeed
            then highWindShutdown;
        transition ratedToShutdown
            first rated
            if windSpeed > cutOutWindSpeed
            then highWindShutdown;
        transition shutdownToStopped
            first highWindShutdown
            if windSpeed < startWindSpeed
            then stopped;
    }
}
