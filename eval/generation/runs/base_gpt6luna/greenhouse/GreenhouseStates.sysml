package GreenhouseStates {
    private import GreenhouseTypes::*;

    state def GreenhouseControlMode {
        attribute measuredTemperature : TemperatureC;
        attribute upperTemperatureLimit : TemperatureC;
        attribute measuredHumidity : HumidityPercent;

        state daytimeControl;
        state nighttimeControl;
        state highTemperatureWarning;
        state irrigationInProgress;
        state maintenance;

        transition daytimeToHighTemperature
            first daytimeControl
            then highTemperatureWarning
            if measuredTemperature > upperTemperatureLimit;

        transition nighttimeToHighTemperature
            first nighttimeControl
            then highTemperatureWarning
            if measuredTemperature > upperTemperatureLimit;

        transition daytimeToNighttime
            first daytimeControl
            accept Sunset
            then nighttimeControl;

        transition nighttimeToDaytime
            first nighttimeControl
            accept Sunrise
            then daytimeControl;

        transition warningToDaytime
            first highTemperatureWarning
            then daytimeControl
            if measuredTemperature <= upperTemperatureLimit;

        transition warningToNighttime
            first highTemperatureWarning
            accept Sunset
            then nighttimeControl
            if measuredTemperature <= upperTemperatureLimit;

        transition daytimeToIrrigation
            first daytimeControl
            accept StartIrrigation
            then irrigationInProgress;

        transition irrigationToDaytime
            first irrigationInProgress
            accept IrrigationComplete
            then daytimeControl;

        transition nighttimeToMaintenance
            first nighttimeControl
            accept StartMaintenance
            then maintenance;

        transition maintenanceToDaytime
            first maintenance
            accept MaintenanceComplete
            then daytimeControl;
    }
}
