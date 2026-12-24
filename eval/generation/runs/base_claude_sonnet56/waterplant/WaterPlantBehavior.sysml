package WaterPlantBehavior {
    private import ScalarValues::*;
    private import WaterPlantDefinitions::*;

    action def IntakeWater {
        in item source : RawWater;
        out item drawn : RawWater;
    }
    action def CoagulateAndSettle {
        in item drawn : RawWater;
        out item settled : FlocculatedWater;
    }
    action def FilterWater {
        in item settled : FlocculatedWater;
        out item filtered : FilteredWater;
    }
    action def Disinfect {
        in item filtered : FilteredWater;
        out item disinfected : CleanWater;
    }
    action def CheckAndDeliver {
        in item disinfected : CleanWater;
        out item delivered : CleanWater;
    }

    action def PurifyRawWater {
        doc /* 原水を浄化する */
        in item rawWater : RawWater;
        out item cleanWater : CleanWater;

        action intake : IntakeWater {
            in item source = PurifyRawWater::rawWater;
            out item drawn;
        }
        action coagulate : CoagulateAndSettle;
        action filtration : FilterWater;
        action disinfect : Disinfect;
        action deliver : CheckAndDeliver {
            in item disinfected;
            out item delivered;
        }

        first start then intake;
        first intake then coagulate;
        first coagulate then filtration;
        first filtration then disinfect;
        first disinfect then deliver;
        first deliver then done;

        flow from intake.drawn to coagulate.drawn;
        flow from coagulate.settled to filtration.settled;
        flow from filtration.filtered to disinfect.filtered;
        flow from disinfect.disinfected to deliver.disinfected;

        bind cleanWater = deliver.delivered;
    }

    attribute def StopCommand;
    attribute def StartCommand;
    attribute def FaultDetected;
    attribute def FaultCleared;
    attribute def BackwashCompleted;

    state def OperationStates {
        doc /* 設備の運転の状態 */
        in attribute headLoss : Real;          // m
        in attribute headLossLimit : Real;     // m
        in attribute rawTurbidity : Real;      // 度
        in attribute rawTurbidityLimit : Real; // 度

        entry; then stopped;

        state stopped;
        state normal;
        state backwashing;
        state highTurbidity;
        state abnormal;

        transition stopped_to_normal
            first stopped
            accept StartCommand
            then normal;
        transition normal_to_backwashing
            first normal
            accept when headLoss >= headLossLimit
            then backwashing;
        transition backwashing_to_normal
            first backwashing
            accept BackwashCompleted
            then normal;
        transition normal_to_highTurbidity
            first normal
            accept when rawTurbidity > rawTurbidityLimit
            then highTurbidity;
        transition highTurbidity_to_normal
            first highTurbidity
            accept when rawTurbidity <= rawTurbidityLimit
            then normal;
        transition highTurbidity_to_backwashing
            first highTurbidity
            accept when headLoss >= headLossLimit
            then backwashing;
        transition normal_to_stopped
            first normal
            accept StopCommand
            then stopped;
        transition highTurbidity_to_stopped
            first highTurbidity
            accept StopCommand
            then stopped;
        transition normal_to_abnormal
            first normal
            accept FaultDetected
            then abnormal;
        transition backwashing_to_abnormal
            first backwashing
            accept FaultDetected
            then abnormal;
        transition highTurbidity_to_abnormal
            first highTurbidity
            accept FaultDetected
            then abnormal;
        transition abnormal_to_stopped
            first abnormal
            accept FaultCleared
            then stopped;
    }
}
