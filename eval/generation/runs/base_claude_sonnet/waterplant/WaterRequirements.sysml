package WaterRequirements {
    import WaterDefs::*;
    import WaterStructure::*;
    import ScalarValues::*;

    requirement def <'R'> WaterQualityRequirement {
        doc /* 浄水の水質に関する要求 */
    }

    requirement turbidityReq : WaterQualityRequirement {
        doc /* 浄水の濁度は 0.1 度以下であること */
        attribute <'ID'> reqId : String = "WP-REQ-001";
        attribute treatedTurbidity : Real;
        require constraint { treatedTurbidity <= 0.1 }
    }

    requirement chlorineReq : WaterQualityRequirement {
        doc /* 浄水の残留塩素は 0.1〜1.0 mg/L であること */
        attribute <'ID'> reqId : String = "WP-REQ-002";
        attribute residualChlorine : Real;
        require constraint { residualChlorine >= 0.1 and residualChlorine <= 1.0 }
    }

    requirement capacityReq : WaterQualityRequirement {
        doc /* 処理能力は 5000 m3/日以上であること */
        attribute <'ID'> reqId : String = "WP-REQ-003";
        attribute plantCapacity : Real;
        require constraint { plantCapacity >= 5000.0 }
    }

    // 充足
    satisfy turbidityReq by waterSystem.plant.turbidityMeter;
    satisfy chlorineReq by waterSystem.plant.chlorineInjector;
    satisfy capacityReq by waterSystem.plant;

    part waterSystem : WaterSystemContext;

    // 検証
    verification def TurbidityVerification {
        doc /* 浄水の濁度を濁度計で測定して要求を確認する */
        objective {
            verify turbidityReq;
        }
    }
}
