package IrrigationBehavior {
    private import ScalarValues::*;
    private import IrrigationStructure::*;

    action def CheckSoilAndForecast {
        in item soilMoisture : Real;
        in item rainDetected : Boolean;
        in item precipitationForecast : Real;
    }

    action def DecideWhetherToWater {
        in item soilMoisture : Real;
        in item precipitationForecast : Real;
        out item wateringRequired : Boolean;
    }

    action def WaterZone {
        in item zoneNumber : Integer;
        in item wateringRate : Real;
        in item wateringDuration : Real;
    }

    action def MorningWatering {
        in item soilMoisture : Real;
        in item rainDetected : Boolean;
        in item precipitationForecast : Real;
        in item wateringRate : Real;
        in item wateringDuration : Real;
        out item wateringRequired : Boolean;

        action checkConditions : CheckSoilAndForecast;
        action decide : DecideWhetherToWater;
        action waterZone1 : WaterZone;
        action waterZone2 : WaterZone;

        first checkConditions then decide then waterZone1 then waterZone2;
    }

    part def MorningWateringController {
        part controller : IrrigationController {
            perform action morningWatering : MorningWatering;
        }
    }
}
