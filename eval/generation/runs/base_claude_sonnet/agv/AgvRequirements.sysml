package AgvRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import AgvStructure::*;

    requirement def <'R-001'> TotalMassRequirement {
        doc /* AGV の総質量は 250 kg 以下であること。 */
        subject agv : Agv;
        attribute massLimit : MassValue = 250 [kg];
        require constraint { agv.totalMass <= massLimit }
    }

    requirement def <'R-002'> MaxSpeedRequirement {
        doc /* AGV の最高速度は 2 m/s 以下であること。 */
        subject agv : Agv;
        attribute speedLimit : SpeedValue = 2 [m / s];
        require constraint { agv.maxSpeed <= speedLimit }
    }

    requirement def <'R-003'> OperatingTimeRequirement {
        doc /* 連続稼働時間は 8 時間（28800 s）以上であること。 */
        subject agv : Agv;
        attribute minRuntime : DurationValue = 28800 [s];
        require constraint { agv.runtime >= minRuntime }
    }

    // 設計による充足
    part agvDesign : Agv;

    satisfy requirement massReq : TotalMassRequirement by agvDesign;
    satisfy requirement speedReq : MaxSpeedRequirement by agvDesign;
    satisfy requirement runtimeReq : OperatingTimeRequirement by agvDesign;
}
