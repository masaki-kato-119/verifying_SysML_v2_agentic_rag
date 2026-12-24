package DoorStateMachine {
    private import ISQ::*;
    private import SI::*;
    private import DoorDefinitions::*;

    state def DoorStates {
        in attribute vehicleSpeed : SpeedValue;

        entry; then closedLocked;

        state closedLocked;
        state opening;
        state opened;
        state closing;
        state reopening;

        transition startOpening
            first closedLocked
            accept OpenRequest
            if vehicleSpeed <= 3 ['km/h']
            then opening;
        transition finishOpening
            first opening
            accept FullyOpened
            then opened;
        transition startClosing
            first opened
            accept CloseRequest
            then closing;
        transition finishClosing
            first closing
            accept FullyClosed
            then closedLocked;
        transition detectObstacle
            first closing
            accept ObstacleDetected
            then reopening;
        transition finishReopening
            first reopening
            accept FullyOpened
            then opened;
    }
}
