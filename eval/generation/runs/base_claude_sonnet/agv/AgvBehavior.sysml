package AgvBehavior {
    import ScalarValues::*;
    import AgvDefs::*;

    action def ReceiveCommand {
        in command : Command;
        out accepted : Command;
    }
    action def PlanRoute {
        in command : Command;
        out route : Route;
    }
    action def Drive {
        in route : Route;
        out arrived : Boolean;
    }
    action def LoadUnload {
        in arrived : Boolean;
        out done : Boolean;
    }
    action def ReportCompletion {
        in done : Boolean;
        out report : StatusReport;
    }

    action def TransportTask {
        in command : Command;
        out report : StatusReport;

        first start;
        then action receiveCommand : ReceiveCommand;
        then action planRoute : PlanRoute;
        then action drive : Drive;
        then action loadUnload : LoadUnload;
        then action reportCompletion : ReportCompletion;
        then done;

        bind receiveCommand.command = command;
        flow from receiveCommand.accepted to planRoute.command;
        flow from planRoute.route to drive.route;
        flow from drive.arrived to loadUnload.arrived;
        flow from loadUnload.done to reportCompletion.done;
        bind report = reportCompletion.report;
    }

    state def AgvStateMachine {
        entry; then idle;

        state idle;
        state moving;
        state loading;
        state charging;
        state emergencyStop;

        transition idleToMoving
            first idle
            accept TaskAssigned
            then moving;
        transition movingToLoading
            first moving
            accept ArrivedAtStation
            then loading;
        transition loadingToIdle
            first loading
            accept LoadingDone
            then idle;
        transition idleToCharging
            first idle
            accept BatteryLow
            then charging;
        transition movingToCharging
            first moving
            accept BatteryLow
            then charging;
        transition chargingToIdle
            first charging
            accept ChargeComplete
            then idle;
        transition movingToStop
            first moving
            accept ObstacleDetected
            then emergencyStop;
        transition loadingToStop
            first loading
            accept ObstacleDetected
            then emergencyStop;
        transition idleToStop
            first idle
            accept ObstacleDetected
            then emergencyStop;
        transition stopToIdle
            first emergencyStop
            accept EmergencyCleared
            then idle;
    }
}
