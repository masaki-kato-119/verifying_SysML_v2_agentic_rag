package AGVStates {
    event def ObstacleDetected;
    event def BatteryLow;
    event def TaskReceived;
    event def TaskCompleted;
    event def ChargingCompleted;
    event def EmergencyCleared;

    state def AGVStateMachine {
        state Idle;
        state Driving;
        state Unloading;
        state Charging;
        state EmergencyStop;

        transition startTask
            first Idle
            then Driving
            accept TaskReceived;

        transition beginUnloading
            first Driving
            then Unloading
            accept TaskCompleted;

        transition finishUnloading
            first Unloading
            then Idle;

        transition lowBatteryWhileIdle
            first Idle
            then Charging
            accept BatteryLow;

        transition lowBatteryWhileDriving
            first Driving
            then Charging
            accept BatteryLow;

        transition chargingComplete
            first Charging
            then Idle
            accept ChargingCompleted;

        transition obstacleDuringDriving
            first Driving
            then EmergencyStop
            accept ObstacleDetected;

        transition obstacleDuringUnloading
            first Unloading
            then EmergencyStop
            accept ObstacleDetected;

        transition resumeAfterEmergency
            first EmergencyStop
            then Idle
            accept EmergencyCleared;
    }
}
