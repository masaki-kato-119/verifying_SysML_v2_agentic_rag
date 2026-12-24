package AgvRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import AgvStructure::*;

    requirement def TotalMassRequirement {
        doc /* 総質量（自重と最大積載量の和）は上限以下とする。 */
        subject agv : Agv;
        attribute massLimit : MassValue;
        require constraint { agv.totalMass <= massLimit }
    }
    requirement def MaxSpeedRequirement {
        doc /* 最高速度は上限以下とする。 */
        subject agv : Agv;
        attribute speedLimit : SpeedValue;
        require constraint { agv.maxSpeed <= speedLimit }
    }
    requirement def EnduranceRequirement {
        doc /* 連続稼働時間は下限以上とする。 */
        subject agv : Agv;
        attribute minimumTime : DurationValue;
        require constraint { agv.operatingTime >= minimumTime }
    }

    requirement <'R-001'> totalMassReq : TotalMassRequirement {
        subject agv : Agv;
        attribute :>> massLimit = 250 [kg];
    }
    requirement <'R-002'> maxSpeedReq : MaxSpeedRequirement {
        subject agv : Agv;
        attribute :>> speedLimit = 2 [m/s];
    }
    requirement <'R-003'> enduranceReq : EnduranceRequirement {
        subject agv : Agv;
        attribute :>> minimumTime = 8 [h];
    }

    satisfy totalMassReq by agvSystem.agv;
    satisfy maxSpeedReq by agvSystem.agv;
    satisfy enduranceReq by agvSystem.agv;

    verification def TotalMassTest {
        subject agv : Agv;
        objective {
            verify totalMassReq;
        }
        return verdict : VerdictKind = PassIf(agv.totalMass <= totalMassReq.massLimit);
    }
    verification totalMassTest : TotalMassTest {
        subject agv :>> agv = agvSystem.agv;
    }
}
