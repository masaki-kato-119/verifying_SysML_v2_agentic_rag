package EvRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import EvStructure::*;

    requirement def OutputPowerRequirement {
        doc /* 最大出力は下限値以上とする。 */
        subject stand : ChargingStand;
        attribute minPower : PowerValue;
        require constraint { stand.converter.maxOutputPower >= minPower }
    }
    requirement def InsulationStopRequirement {
        doc /* 絶縁不良を制限時間以内に検知して給電を停止する。 */
        subject stand : ChargingStand;
        attribute maxStopTime : DurationValue;
        require constraint { stand.insulationMonitor.detectionAndStopTime <= maxStopTime }
    }
    requirement def EfficiencyRequirement {
        doc /* 変換効率は下限値以上とする。 */
        subject stand : ChargingStand;
        attribute minEfficiencyPercent : Real;
        require constraint { stand.converter.efficiencyPercent >= minEfficiencyPercent }
    }

    requirement <'R-001'> outputPower : OutputPowerRequirement {
        subject stand : ChargingStand;
        attribute :>> minPower = 90 [kW];
    }
    requirement <'R-002'> insulationStop : InsulationStopRequirement {
        subject stand : ChargingStand;
        attribute :>> maxStopTime = 1 [s];
    }
    requirement <'R-003'> efficiency : EfficiencyRequirement {
        subject stand : ChargingStand;
        attribute :>> minEfficiencyPercent = 94.0;
    }

    satisfy outputPower by chargingSystem.stand;
    satisfy insulationStop by chargingSystem.stand;
    satisfy efficiency by chargingSystem.stand;

    verification def InsulationStopTest {
        subject stand : ChargingStand;
        objective {
            verify insulationStop;
        }
        return verdict : VerdictKind = PassIf(stand.insulationMonitor.detectionAndStopTime <= insulationStop.maxStopTime);
    }
    verification insulationStopTest : InsulationStopTest {
        subject stand = chargingSystem.stand;
    }
}
