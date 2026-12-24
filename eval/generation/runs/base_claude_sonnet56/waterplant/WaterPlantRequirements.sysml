package WaterPlantRequirements {
    private import ScalarValues::*;
    private import VerificationCases::*;
    private import WaterPlantStructure::*;

    requirement def TurbidityRequirement {
        doc /* 浄水の濁度は上限(0.1 度)以下であること */
        subject plant : WaterPlant;
        require constraint { plant.treatedTurbidity <= 0.1 }
    }
    requirement def ResidualChlorineRequirement {
        doc /* 残留塩素は 0.1 mg/L 以上 1.0 mg/L 以下であること */
        subject plant : WaterPlant;
        require constraint {
            plant.residualChlorine >= 0.1 and plant.residualChlorine <= 1.0
        }
    }
    requirement def CapacityRequirement {
        doc /* 処理能力は 5000 m^3/日 以上であること */
        subject plant : WaterPlant;
        require constraint { plant.capacity >= 5000.0 }
    }

    requirement <'WP-REQ-001'> turbidityRequirement : TurbidityRequirement;
    requirement <'WP-REQ-002'> chlorineRequirement : ResidualChlorineRequirement;
    requirement <'WP-REQ-003'> capacityRequirement : CapacityRequirement;

    satisfy turbidityRequirement by waterSupply.plant;
    satisfy chlorineRequirement by waterSupply.plant;
    satisfy capacityRequirement by waterSupply.plant;

    verification def TurbidityTest {
        doc /* 濁度計の測定値で浄水の濁度を確認する */
        subject plant : WaterPlant;
        objective {
            verify turbidityRequirement;
        }
        action measureTurbidity {
            out attribute measured : Real = plant.treatedTurbidity;
        }
        return verdict : VerdictKind = PassIf(measureTurbidity.measured <= 0.1);
    }

    verification turbidityTest : TurbidityTest {
        subject plant = waterSupply.plant;
    }
}
