package VacuumBehavior {
    private import ScalarValues::*;

    item def RoomDescription {
        attribute roomArea_m2 : Real;
    }

    item def RoomMap {
        attribute mapVersion : Integer;
    }

    item def CleaningRoute {
        attribute waypointCount : Integer;
    }

    item def CleaningReport {
        attribute coveragePercent : Real;
    }

    item def CleaningProgress {
        attribute progressPercent : Real;
    }

    item def FinalCleaningReport {
        attribute coveragePercent : Real;
        attribute returnedToDock : Boolean;
    }

    action def BuildMap {
        in item room : RoomDescription;
        out item map : RoomMap;
    }

    action def PlanRoute {
        in item map : RoomMap;
        out item route : CleaningRoute;
    }

    action def DriveAlongRoute {
        in item route : CleaningRoute;
        out item progress : CleaningProgress;
    }

    action def GenerateSuction {
        in item route : CleaningRoute;
    }

    action def BrushFloor {
        in item route : CleaningRoute;
    }

    action def CleanAlongRoute {
        in item route : CleaningRoute;
        out item report : CleaningReport;

        action drive : DriveAlongRoute;
        action suction : GenerateSuction;
        action brush : BrushFloor;

        flow route to drive.route;
        flow route to suction.route;
        flow route to brush.route;
        flow drive.progress to report.coveragePercent;

        first drive then suction then brush;
    }

    action def ReturnToDock {
        in item report : CleaningReport;
        out item finalReport : FinalCleaningReport;
    }

    action def CleanRoom {
        in item room : RoomDescription;
        out item cleaningReport : FinalCleaningReport;

        action buildMap : BuildMap;
        action planRoute : PlanRoute;
        action cleanAlongRoute : CleanAlongRoute;
        action returnToDock : ReturnToDock;

        flow room to buildMap.room;
        flow buildMap.map to planRoute.map;
        flow planRoute.route to cleanAlongRoute.route;
        flow cleanAlongRoute.report to returnToDock.report;
        flow returnToDock.finalReport to cleaningReport;

        first buildMap then planRoute then cleanAlongRoute then returnToDock;
    }
}
