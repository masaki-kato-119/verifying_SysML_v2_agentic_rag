package SatPowerRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import SatPowerDefs::*;
    import SatPowerStructure::*;
    import SatPowerBehavior::*;

    requirement def DepthOfDischargeLimit {
        doc /* バッテリーの放電深度は 30 % 以下であること。 */
        attribute dod : DepthOfDischargePct;
        attribute maxDoD : Real = 30.0;
        subject power : PowerSubsystem;
        require constraint { dod <= maxDoD }
    }

    requirement def BusVoltageRange {
        doc /* バス電圧は 28 V ± 2 V の範囲内であること。 */
        attribute busV : BusVoltageV;
        attribute nominalV : Real = 28.0;
        attribute toleranceV : Real = 2.0;
        subject power : PowerSubsystem;
        require constraint { busV >= nominalV - toleranceV and busV <= nominalV + toleranceV }
    }

    requirement def SunlitGenerationPower {
        doc /* 日照時の発電電力は 100 W 以上であること。 */
        attribute generated : ISQ::PowerValue;
        attribute minPower : ISQ::PowerValue = 100.0 [W];
        subject power : PowerSubsystem;
        require constraint { generated >= minPower }
    }

    requirement dodReq : DepthOfDischargeLimit {
        doc /* REQ-PWR-001 */
        attribute redefines dod = satellite.power.depthOfDischarge;
    }
    requirement busVoltageReq : BusVoltageRange {
        doc /* REQ-PWR-002 */
        attribute redefines busV = satellite.power.busVoltage;
    }
    requirement generationReq : SunlitGenerationPower {
        doc /* REQ-PWR-003 */
        attribute redefines generated = satellite.power.totalGeneratedPower;
    }

    // ---- satisfy ----
    satisfy dodReq by satellite.power;
    satisfy busVoltageReq by satellite.power;
    satisfy generationReq by satellite.power;

    // ---- 検証 ----
    verification def GenerationPowerTest {
        subject testedSystem : PowerSubsystem;
        objective {
            verify generationReq;
        }
    }

    part generationTestSetup {
        // 日照時の発電電力試験により REQ-PWR-003 を検証する
        verification generationTest : GenerationPowerTest {
            subject testedSystem = satellite.power;
        }
    }
}
