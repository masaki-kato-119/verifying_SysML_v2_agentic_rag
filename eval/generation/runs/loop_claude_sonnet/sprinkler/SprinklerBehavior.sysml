package SprinklerBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def SoilMoistureReading {
        attribute moisture : Real;
    }
    item def RainReading {
        attribute raining : Boolean;
    }
    item def RainForecast {
        attribute rainExpected : Boolean;
    }
    item def ValveCommand {
        attribute open : Boolean;
    }

    calc def WaterPerRun {
        in flowRate : VolumeFlowRateValue;
        in duration : DurationValue;
        in zones : Natural;
        return : VolumeValue = flowRate * duration * zones;
    }

    action def CheckConditions {
        in item soil : SoilMoistureReading;
        in item rain : RainReading;
        in item forecast : RainForecast;
        out attribute moisture : Real = soil.moisture;
        out attribute rainExpected : Boolean = rain.raining or forecast.rainExpected;
    }
    action def DecideWatering {
        in attribute moisture : Real;
        in attribute rainExpected : Boolean;
        in attribute threshold : Real;
        out attribute needed : Boolean = moisture < threshold and not rainExpected;
    }
    action def WaterZone {
        in attribute needed : Boolean;
        in attribute duration : DurationValue;
        out item command : ValveCommand;
    }

    action def MorningWatering {
        in item soil : SoilMoistureReading;
        in item rain : RainReading;
        in item forecast : RainForecast;
        in attribute threshold : Real;
        in attribute duration : DurationValue;
        out item zone1Command : ValveCommand;
        out item zone2Command : ValveCommand;

        first start;
        then action check : CheckConditions;
        then action decideNeed : DecideWatering;
        then action waterZone1 : WaterZone;
        then action waterZone2 : WaterZone;
        then done;

        bind check.soil = soil;
        bind check.rain = rain;
        bind check.forecast = forecast;
        flow check.moisture to decideNeed.moisture;
        flow check.rainExpected to decideNeed.rainExpected;
        bind decideNeed.threshold = threshold;
        flow decideNeed.needed to waterZone1.needed;
        flow decideNeed.needed to waterZone2.needed;
        bind waterZone1.duration = duration;
        bind waterZone2.duration = duration;
        bind zone1Command = waterZone1.command;
        bind zone2Command = waterZone2.command;
    }
}
