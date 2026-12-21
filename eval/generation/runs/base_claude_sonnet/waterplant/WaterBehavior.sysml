package WaterBehavior {
    import WaterDefs::*;
    import ScalarValues::*;

    // 原水を浄化するアクション
    action def Intake {
        in rawWater : RawWater;
        out intakeWater : RawWater;
    }
    action def Coagulate {
        in intakeWater : RawWater;
        out settledWater : RawWater;
    }
    action def Filter {
        in settledWater : RawWater;
        out filteredWater : RawWater;
    }
    action def Disinfect {
        in filteredWater : RawWater;
        out disinfectedWater : TreatedWater;
    }
    action def CheckAndDeliver {
        in disinfectedWater : TreatedWater;
        out deliveredWater : TreatedWater;
    }

    action def PurifyWater {
        in rawWater : RawWater;
        out treatedWater : TreatedWater;

        action intake : Intake;
        action coagulate : Coagulate;
        action filter : Filter;
        action disinfect : Disinfect;
        action deliver : CheckAndDeliver;

        bind intake.rawWater = rawWater;
        flow from intake.intakeWater to coagulate.intakeWater;
        flow from coagulate.settledWater to filter.settledWater;
        flow from filter.filteredWater to disinfect.filteredWater;
        flow from disinfect.disinfectedWater to deliver.disinfectedWater;
        bind treatedWater = deliver.deliveredWater;

        first start;
        then intake;
        then coagulate;
        then filter;
        then disinfect;
        then deliver;
        then done;
    }

    // 設備の運転の状態機械
    state def PlantOperation {
        attribute filterHeadLoss : Real;
        attribute headLossLimit : Real;
        attribute rawTurbidity : Real;
        attribute turbidityLimit : Real;

        entry; then normalOperation;

        state normalOperation;
        state backwashing;
        state highTurbidityOperation;
        state stopped;
        state fault;

        transition normalToBackwash
            first normalOperation
            if filterHeadLoss >= headLossLimit
            then backwashing;
        transition backwashToNormal
            first backwashing
            if filterHeadLoss < headLossLimit
            then normalOperation;
        transition normalToHighTurbidity
            first normalOperation
            if rawTurbidity > turbidityLimit
            then highTurbidityOperation;
        transition highTurbidityToNormal
            first highTurbidityOperation
            if rawTurbidity <= turbidityLimit
            then normalOperation;
        transition normalToStopped
            first normalOperation
            accept stopCommand : OperationCommand
            then stopped;
        transition stoppedToNormal
            first stopped
            accept startCommand : OperationCommand
            then normalOperation;
        transition normalToFault
            first normalOperation
            accept faultSignal : AlarmSignal
            then fault;
    }

    // 必要なろ過面積の計算（m3/日 ÷ m/日 = m2）
    calc def RequiredFiltrationArea {
        in capacity : Real;        // 処理能力 m3/日
        in filtrationRate : Real;  // ろ過速度 m/日
        return area : Real = capacity / filtrationRate;
    }
}
