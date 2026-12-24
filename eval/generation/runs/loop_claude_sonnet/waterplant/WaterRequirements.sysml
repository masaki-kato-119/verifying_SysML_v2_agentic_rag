package WaterRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import WaterStructure::*;

    requirement def TurbidityRequirement {
        doc /* 浄水の濁度は上限以下とする。 */
        subject plant : WaterPlant;
        attribute maxTurbidity : Real;
        require constraint { plant.treatedTurbidimeter.turbidity <= maxTurbidity }
    }
    requirement def ChlorineRequirement {
        doc /* 残留塩素は下限以上かつ上限以下とする。 */
        subject plant : WaterPlant;
        attribute minChlorine : MassConcentrationValue;
        attribute maxChlorine : MassConcentrationValue;
        require constraint {
            plant.chlorineMeter.residualChlorine >= minChlorine and
            plant.chlorineMeter.residualChlorine <= maxChlorine
        }
    }
    requirement def CapacityRequirement {
        doc /* 処理能力は下限以上とする。 */
        subject plant : WaterPlant;
        attribute minCapacity : VolumeFlowRateValue;
        require constraint { plant.capacity >= minCapacity }
    }

    requirement <'R-001'> treatedTurbidity : TurbidityRequirement {
        subject plant : WaterPlant;
        attribute :>> maxTurbidity = 0.1;
    }
    requirement <'R-002'> residualChlorine : ChlorineRequirement {
        subject plant : WaterPlant;
        attribute :>> minChlorine = 0.1 [g/m^3];
        attribute :>> maxChlorine = 1.0 [g/m^3];
    }
    requirement <'R-003'> treatmentCapacity : CapacityRequirement {
        subject plant : WaterPlant;
        attribute :>> minCapacity = 5000 [m^3/day];
    }

    satisfy treatedTurbidity by waterSupply.plant;
    satisfy residualChlorine by waterSupply.plant;
    satisfy treatmentCapacity by waterSupply.plant;

    verification def TurbidityTest {
        subject plant : WaterPlant;
        objective {
            verify treatedTurbidity;
        }
        return verdict : VerdictKind =
            PassIf(plant.treatedTurbidimeter.turbidity <= treatedTurbidity.maxTurbidity);
    }
    verification turbidityTest : TurbidityTest {
        subject plant = waterSupply.plant;
    }
}
