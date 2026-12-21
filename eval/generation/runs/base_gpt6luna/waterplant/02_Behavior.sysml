package Behavior {
    private import Definitions::*;

    action def IntakeRawWater {
        in item rawWater : Water;
        out item intakenWater : Water;
    }

    action def CoagulateAndSettle {
        in item intakenWater : Water;
        out item settledWater : Water;
    }

    action def RapidFilter {
        in item settledWater : Water;
        out item filteredWater : Water;
    }

    action def Disinfect {
        in item filteredWater : Water;
        out item disinfectedWater : Water;
    }

    action def CheckQualityAndSend {
        in item disinfectedWater : Water;
        out item sentWater : Water;
    }

    action def PurifyRawWater {
        in item rawWater : Water;
        out item treatedWater : Water;

        action intake : IntakeRawWater;
        action coagulateAndSettle : CoagulateAndSettle;
        action filter : RapidFilter;
        action disinfect : Disinfect;
        action checkAndSend : CheckQualityAndSend;

        flow rawWater to intake.rawWater;
        flow intake.intakenWater to coagulateAndSettle.intakenWater;
        flow coagulateAndSettle.settledWater to filter.settledWater;
        flow filter.filteredWater to disinfect.filteredWater;
        flow disinfect.disinfectedWater to checkAndSend.disinfectedWater;
        flow checkAndSend.sentWater to treatedWater;

        first intake;
        then coagulateAndSettle;
        then filter;
        then disinfect;
        then checkAndSend;
    }
}
