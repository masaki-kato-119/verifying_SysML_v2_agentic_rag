package Requirements {
    import Definitions::*;
    import Structure::*;

    requirement def MaxPowerRequirement {
        doc /* 充電スタンドの最大出力は 90 kW 以上であること。 */
        subject station : ChargingStation;
        require constraint { station.maxOutputPowerKW >= 90 }
    }

    requirement def InsulationFaultRequirement {
        doc /* 絶縁不良を 1 s 以内に検知して給電を停止すること。 */
        subject station : ChargingStation;
        attribute detectionTimeS : Real;
        require constraint { detectionTimeS <= 1 }
    }

    requirement def EfficiencyRequirement {
        doc /* 電力変換器の変換効率は 94 % 以上であること。 */
        subject station : ChargingStation;
        require constraint { station.efficiencyPercent >= 94 }
    }

    requirement <'REQ-001'> maxPowerReq : MaxPowerRequirement;
    requirement <'REQ-002'> insulationReq : InsulationFaultRequirement;
    requirement <'REQ-003'> efficiencyReq : EfficiencyRequirement;

    satisfy maxPowerReq by scene.station;
    satisfy insulationReq by scene.station;
    satisfy efficiencyReq by scene.station;

    verification def EfficiencyMeasurement {
        subject station : ChargingStation;
        objective {
            verify requirement efficiencyReq2 : EfficiencyRequirement;
        }
    }

    verification efficiencyTest : EfficiencyMeasurement;
}
