package SprinklerBehavior {
    import ScalarValues::*;
    import SprinklerStructure::*;

    // 1 回に使う水量の計算: 散水量 (L/min) × 散水時間 (min) × 区画数
    calc def WaterVolumePerRun {
        in wateringRate : Real;     // L/min
        in wateringDuration : Real; // min
        in zoneCount : Integer;
        return volume : Real = wateringRate * wateringDuration * zoneCount; // L
    }

    action def CheckConditions {
        in soilMoisture : Real;
        in rainProbability : Real;
        out moistureOk : Real;
        out forecastOk : Real;
    }

    action def DecideWatering {
        in soilMoisture : Real;
        in rainProbability : Real;
        in moistureThreshold : Real;
        out needWatering : Boolean;
    }

    action def WaterZone {
        in zone : Integer;
        in wateringRate : Real;
        in wateringDuration : Real;
    }

    action def WaterInMorning {
        in soilMoisture : Real;
        in rainProbability : Real;
        in moistureThreshold : Real;
        in wateringRate : Real;
        in wateringDuration : Real;
        out needWatering : Boolean;

        first start;
        then action check : CheckConditions {
            in soilMoisture = WaterInMorning::soilMoisture;
            in rainProbability = WaterInMorning::rainProbability;
        }
        then action decide : DecideWatering {
            in soilMoisture = WaterInMorning::soilMoisture;
            in rainProbability = WaterInMorning::rainProbability;
            in moistureThreshold = WaterInMorning::moistureThreshold;
            out needWatering = WaterInMorning::needWatering;
        }
        then action waterZone1 : WaterZone {
            in zone = 1;
            in wateringRate = WaterInMorning::wateringRate;
            in wateringDuration = WaterInMorning::wateringDuration;
        }
        then action waterZone2 : WaterZone {
            in zone = 2;
            in wateringRate = WaterInMorning::wateringRate;
            in wateringDuration = WaterInMorning::wateringDuration;
        }
        then done;
    }

    // perform で制御器に「朝の散水をする」を割り当てる
    part def SprinklerWithBehavior :> SprinklerSystem {
        part :>> controller {
            perform action morningWatering : WaterInMorning;
        }
    }
}
