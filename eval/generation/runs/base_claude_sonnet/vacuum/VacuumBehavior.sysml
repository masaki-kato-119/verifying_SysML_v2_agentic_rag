package VacuumBehavior {
    import ScalarValues::*;
    import VacuumDefinitions::*;

    action def BuildMap {
        in item request : CleaningRequest;
        out item roomMap : RoomMap;
    }
    action def PlanRoute {
        in item roomMap : RoomMap;
        out item routePlan : RoutePlan;
    }
    action def CleanWhileDriving {
        in item routePlan : RoutePlan;
        out item report : CleaningReport;
    }
    action def ReturnToDock {
        in item report : CleaningReport;
        out item finalStatus : StatusNotice;
    }

    action def CleanRoom {
        in item request : CleaningRequest;
        out item result : StatusNotice;

        action buildMap : BuildMap {
            in item request;
            out item roomMap;
        }
        action planRoute : PlanRoute {
            in item roomMap;
            out item routePlan;
        }
        action cleanWhileDriving : CleanWhileDriving {
            in item routePlan;
            out item report;
        }
        action returnToDock : ReturnToDock {
            in item report;
            out item finalStatus;
        }

        bind request = buildMap.request;
        flow buildMap.roomMap to planRoute.roomMap;
        flow planRoute.routePlan to cleanWhileDriving.routePlan;
        flow cleanWhileDriving.report to returnToDock.report;
        bind result = returnToDock.finalStatus;

        first start;
        then action buildMapStep : BuildMap;
    }
}
