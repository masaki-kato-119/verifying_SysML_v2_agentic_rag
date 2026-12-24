package AgvBehavior {
    private import ScalarValues::*;
    private import AgvDefs::*;

    action def ReceiveCommand {
        in item command : TransportCommand;
        out item task : TransportCommand;
    }
    action def PlanRoute {
        in item task : TransportCommand;
        out item route : Route;
    }
    action def Travel {
        in item route : Route;
        out item arrival : ArrivalNotice;
    }
    action def TransferLoad {
        in item arrival : ArrivalNotice;
        out item outcome : TransferResult;
    }
    action def ReportCompletion {
        in item outcome : TransferResult;
        out item report : CompletionReport;
    }

    action def ExecuteTransport {
        doc /* 搬送タスクを実行する */
        in item command : TransportCommand;
        out item report : CompletionReport;

        first start;
        then action receive : ReceiveCommand {
            in item :>> command = ExecuteTransport::command;
        }
        then action plan : PlanRoute;
        then action travel : Travel;
        then action transfer : TransferLoad;
        then action notify : ReportCompletion;
        then done;

        flow receive.task to plan.task;
        flow plan.route to travel.route;
        flow travel.arrival to transfer.arrival;
        flow transfer.outcome to notify.outcome;
        bind report = notify.report;
    }

    state def AgvStates {
        in attribute batteryLevel : Real;
        attribute lowBatteryLevel : Real default 0.2;

        entry; then idle;
        state idle;
        state moving;
        state transferring;
        state charging;
        state emergencyStop;

        transition depart first idle accept TransportCommand then moving;
        transition arrive first moving accept ArrivalNotice then transferring;
        transition finish first transferring accept TransferResult then idle;

        transition stopFromIdle first idle accept ObstacleDetected then emergencyStop;
        transition stopFromMoving first moving accept ObstacleDetected then emergencyStop;
        transition stopFromTransferring first transferring accept ObstacleDetected then emergencyStop;
        transition recover first emergencyStop accept ResetSignal then idle;

        transition lowWhileIdle first idle if batteryLevel < lowBatteryLevel then charging;
        transition lowWhileMoving first moving if batteryLevel < lowBatteryLevel then charging;
        transition lowWhileTransferring first transferring if batteryLevel < lowBatteryLevel then charging;
        transition charged first charging accept ChargeComplete then idle;
    }
}
