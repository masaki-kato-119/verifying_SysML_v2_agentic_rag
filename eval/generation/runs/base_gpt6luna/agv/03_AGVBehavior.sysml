package AGVBehavior {
    private import AGVDefinitions::*;

    action def TransportTaskExecution {
        in item command : WirelessCommand;
        out item completion : CompletionReport;

        action receive : ReceiveCommand;
        action planning : PlanRoute;
        action driving : DriveRoute;
        action handling : LoadUnload;
        action reporting : ReportCompletion;

        flow from command to receive.commandIn;
        flow from receive.orderOut to planning.orderIn;
        flow from planning.routeOut to driving.routeIn;
        flow from driving.arrivalOut to handling.arrivalIn;
        flow from handling.deliveryOut to reporting.deliveryIn;
        flow from reporting.reportOut to completion;

        succession flow from receive to planning;
        succession flow from planning to driving;
        succession flow from driving to handling;
        succession flow from handling to reporting;
    }
}
