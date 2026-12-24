package SprinklerBehavior {
    private import ScalarValues::*;
    private import SprinklerStructure::*;

    calc def TotalWaterUsage {
        doc /* 1 回に使う水量 [L] = 散水量 [L/min] * 散水時間 [min] * 区画数 */
        in flowRateLPerMin : Real;
        in durationMin : Real;
        in zoneCount : Integer;
        return totalWaterL : Real = flowRateLPerMin * durationMin * zoneCount;
    }

    action def CheckConditions {
        in soilMoisturePercent : Real;
        in raining : Boolean;
        in rainExpected : Boolean;
        in thresholdPercent : Real;
        out soilDry : Boolean = soilMoisturePercent < thresholdPercent;
        out rainPresentOrExpected : Boolean = raining or rainExpected;
    }

    action def JudgeWateringNeed {
        in soilDry : Boolean;
        in rainPresentOrExpected : Boolean;
        out wateringNeeded : Boolean = soilDry and not rainPresentOrExpected;
    }

    action def WaterZone {
        in wateringNeeded : Boolean;
        in durationMin : Real;
        out wateredMin : Real = if wateringNeeded ? durationMin else 0.0;
    }

    action def MorningWatering {
        doc /* 朝の散水をする */
        in soilMoisturePercent : Real;
        in raining : Boolean;
        in rainExpected : Boolean;
        in thresholdPercent : Real;
        in durationMin : Real;
        out zone1WateredMin : Real = waterZone1.wateredMin;
        out zone2WateredMin : Real = waterZone2.wateredMin;

        first start;
        then action checkConditions : CheckConditions {
            in soilMoisturePercent = MorningWatering::soilMoisturePercent;
            in raining = MorningWatering::raining;
            in rainExpected = MorningWatering::rainExpected;
            in thresholdPercent = MorningWatering::thresholdPercent;
            out soilDry;
            out rainPresentOrExpected;
        }
        then action judgeNeed : JudgeWateringNeed {
            in soilDry = checkConditions.soilDry;
            in rainPresentOrExpected = checkConditions.rainPresentOrExpected;
            out wateringNeeded;
        }
        then action waterZone1 : WaterZone {
            in wateringNeeded = judgeNeed.wateringNeeded;
            in durationMin = MorningWatering::durationMin;
            out wateredMin;
        }
        then action waterZone2 : WaterZone {
            in wateringNeeded = judgeNeed.wateringNeeded;
            in durationMin = MorningWatering::durationMin;
            out wateredMin;
        }
        then done;
    }

    part sprinklerContext : SprinklerContext {
        part :>> device {
            part :>> controller {
                perform action morningWatering : MorningWatering {
                    in thresholdPercent = moistureThresholdPercent;
                    in durationMin = wateringDurationMin;
                }
            }

            attribute waterPerRunL : Real = TotalWaterUsage(
                flowRateLPerMin,
                controller.wateringDurationMin,
                zoneCount
            );
        }
    }
}
