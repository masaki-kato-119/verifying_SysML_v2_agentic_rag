package EBikeRequirements {
    import ScalarValues::*;
    import EBikeDefinitions::*;
    import EBikeConfiguration::*;

    requirement def AssistSpeedLimitRequirement {
        doc /* 最高アシスト速度（24 km/h）を超えたらアシストしない。 */
        subject bike : EBike;
        attribute assistCutSpeedKmh : Real;
        require constraint {
            bike.maxAssistSpeedKmh <= assistCutSpeedKmh
        }
    }

    requirement def TotalMassRequirement {
        doc /* 総質量は 25 kg 以下とする。 */
        subject bike : EBike;
        attribute massLimitKg : Real;
        require constraint {
            bike.massKg <= massLimitKg
        }
    }

    requirement def RangeRequirement {
        doc /* 航続距離は 60 km 以上とする。 */
        subject bike : EBike;
        attribute minRangeKm : Real;
        require constraint {
            bike.batteryCapacityWh / bike.consumptionWhPerKm >= minRangeKm
        }
    }

    requirement assistSpeedLimitReq : AssistSpeedLimitRequirement {
        attribute :>> assistCutSpeedKmh = 24.0;
    }
    requirement totalMassReq : TotalMassRequirement {
        attribute :>> massLimitKg = 25.0;
    }
    requirement rangeReq : RangeRequirement {
        attribute :>> minRangeKm = 60.0;
    }

    satisfy assistSpeedLimitReq by ebikeSystem.ebike;
    satisfy totalMassReq by ebikeSystem.ebike;
    satisfy rangeReq by ebikeSystem.ebike;

    // 航続距離要求の検証
    verification def RangeVerification {
        subject bike : EBike;
        objective {
            verify rangeReq;
        }
    }
}
