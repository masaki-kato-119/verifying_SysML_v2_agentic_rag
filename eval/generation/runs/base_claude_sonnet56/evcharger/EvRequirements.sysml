package EvRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import EvStructure::*;

    requirement def <'REQ-EV-001'> MaxOutputPowerRequirement {
        doc /* 充電スタンドの最大出力は 90 kW 以上であること。 */
        subject station : ChargingStation;
        require constraint { station.converter.maxOutputPower >= 90000.0 [W] }
    }
    requirement def <'REQ-EV-002'> InsulationFaultStopRequirement {
        doc /* 絶縁不良を 1 s 以内に検知して給電を停止すること。 */
        subject station : ChargingStation;
        require constraint { station.insulationMonitor.detectAndStopTime <= 1.0 [s] }
    }
    requirement def <'REQ-EV-003'> ConversionEfficiencyRequirement {
        doc /* 電力変換効率は 94 % 以上であること。 */
        subject station : ChargingStation;
        require constraint { station.converter.conversionEfficiencyPercent >= 94.0 }
    }

    requirement maxOutputPower : MaxOutputPowerRequirement;
    requirement insulationFaultStop : InsulationFaultStopRequirement;
    requirement conversionEfficiency : ConversionEfficiencyRequirement;

    satisfy maxOutputPower by evChargingSystem.station;
    satisfy insulationFaultStop by evChargingSystem.station;
    satisfy conversionEfficiency by evChargingSystem.station;

    verification def InsulationFaultStopTest {
        subject station : ChargingStation;
        objective {
            verify insulationFaultStop;
        }
        action measureStopTime {
            out attribute stopTime : DurationValue = station.insulationMonitor.detectAndStopTime;
        }
        return verdict : VerdictKind = PassIf(measureStopTime.stopTime <= 1.0 [s]);
    }

    verification insulationFaultStopTest : InsulationFaultStopTest {
        subject station = evChargingSystem.station;
    }
}
