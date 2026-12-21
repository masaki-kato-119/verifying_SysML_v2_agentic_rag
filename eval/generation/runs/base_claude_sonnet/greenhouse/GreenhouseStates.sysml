package GreenhouseStates {
    import ScalarValues::*;
    import GreenhouseDefs::*;

    item def SunsetEvent;
    item def SunriseEvent;
    item def IrrigationStart;
    item def IrrigationEnd;
    item def MaintenanceRequest;
    item def MaintenanceDone;
    item def TemperatureNormal;

    state def ControlModeMachine {
        attribute currentTemperature : Celsius;
        attribute upperLimit : Celsius;

        entry action initialize;
        then daytimeControl;

        state daytimeControl;
        state nightControl;
        state highTemperatureAlert;
        state irrigating;
        state maintenance;

        transition dayToAlert
            first daytimeControl
            if currentTemperature > upperLimit
            then highTemperatureAlert;

        transition dayToNight
            first daytimeControl
            accept SunsetEvent
            then nightControl;

        transition nightToDay
            first nightControl
            accept SunriseEvent
            then daytimeControl;

        transition alertToDay
            first highTemperatureAlert
            accept TemperatureNormal
            then daytimeControl;

        transition dayToIrrigation
            first daytimeControl
            accept IrrigationStart
            then irrigating;

        transition irrigationToDay
            first irrigating
            accept IrrigationEnd
            then daytimeControl;

        transition dayToMaintenance
            first daytimeControl
            accept MaintenanceRequest
            then maintenance;

        transition nightToMaintenance
            first nightControl
            accept MaintenanceRequest
            then maintenance;

        transition maintenanceToDay
            first maintenance
            accept MaintenanceDone
            then daytimeControl;
    }
}
