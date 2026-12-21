package AgvVerification {
    import ScalarValues::*;
    import AgvStructure::*;
    import AgvRequirements::*;

    // 総質量要求を検証する検証ケース
    verification def TotalMassVerification {
        subject testAgv : Agv;
        objective {
            verify requirement massCheck : TotalMassRequirement;
        }
        return verdict : Boolean = testAgv.totalMass <= 250 [kg];
    }

    verification totalMassTest : TotalMassVerification {
        subject testAgv = AgvRequirements::agvDesign;
    }
}
