package DoorStates {
    import ScalarValues::*;

    state def DoorLifecycle {
        in attribute speed_kmh : Real;
        in attribute obstacleDetected : Boolean;
        in attribute openRequested : Boolean;
        in attribute closeRequested : Boolean;

        entry;
        state ClosedLocked;
        state Opening;
        state Open;
        state Closing;
        state Reopening;

        transition openRequest first ClosedLocked then Opening
            if openRequested and speed_kmh <= 3.0;

        transition openingComplete first Opening then Open;

        transition closeRequest first Open then Closing
            if closeRequested;

        transition obstacleReopen first Closing then Reopening
            if obstacleDetected;

        transition reopeningComplete first Reopening then Open;

        transition closingComplete first Closing then ClosedLocked
            if not obstacleDetected;

        transition inhibitOpeningWhileMoving first ClosedLocked then ClosedLocked
            if openRequested and speed_kmh > 3.0;
    }
}
