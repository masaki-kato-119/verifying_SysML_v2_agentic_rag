package SprinklerStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import SprinklerBehavior::*;

    item def Water;

    port def MoisturePort {
        out item reading : SoilMoistureReading;
    }
    port def RainPort {
        out item reading : RainReading;
    }
    port def ValveCommandPort {
        out item command : ValveCommand;
    }
    port def ForecastPort {
        out item forecast : RainForecast;
    }
    port def WaterPort {
        out item water : Water;
    }

    interface def MoistureInterface {
        end source : MoisturePort;
        end sink : ~MoisturePort;
        flow source.reading to sink.reading;
    }
    interface def RainInterface {
        end source : RainPort;
        end sink : ~RainPort;
        flow source.reading to sink.reading;
    }
    interface def ValveCommandInterface {
        end source : ValveCommandPort;
        end sink : ~ValveCommandPort;
        flow source.command to sink.command;
    }
    interface def ForecastInterface {
        end source : ForecastPort;
        end sink : ~ForecastPort;
        flow source.forecast to sink.forecast;
    }
    interface def WaterInterface {
        end source : WaterPort;
        end sink : ~WaterPort;
        flow source.water to sink.water;
    }

    part def Controller {
        attribute moistureThreshold : Real default 30.0 {
            doc /* 土壌水分のしきい値 [%] */
        }
        attribute wateringDuration : DurationValue default 10 [min];
        port moistureIn : ~MoisturePort;
        port rainIn : ~RainPort;
        port forecastIn : ~ForecastPort;
        port valve1Out : ValveCommandPort;
        port valve2Out : ValveCommandPort;

        perform action morningWatering : MorningWatering {
            in item :>> soil;
            in item :>> rain;
            in item :>> forecast;
            in attribute :>> threshold = moistureThreshold;
            in attribute :>> duration = wateringDuration;
        }
    }
    part def SolenoidValve {
        port control : ~ValveCommandPort;
        port inlet : ~WaterPort;
        port outlet : WaterPort;
    }
    part def SoilMoistureSensor {
        port measurement : MoisturePort;
    }
    part def RainSensor {
        port measurement : RainPort;
    }
    part def Pipe {
        port inlet : ~WaterPort;
        port outlet1 : WaterPort;
        port outlet2 : WaterPort;
    }
    part def WaterSupply {
        port outlet : WaterPort;
    }
    part def WeatherService {
        port forecastOut : ForecastPort;
    }

    part def SprinklerSystem {
        attribute flowRate : VolumeFlowRateValue default 12 [L/min] {
            doc /* 散水量 */
        }
        attribute zoneCount : Natural = 2;
        attribute waterPerRun : VolumeValue =
            WaterPerRun(flowRate, controller.wateringDuration, zoneCount);

        port waterIn : ~WaterPort;
        port forecastIn : ~ForecastPort;

        part controller : Controller;
        part valve1 : SolenoidValve;
        part valve2 : SolenoidValve;
        part moistureSensor : SoilMoistureSensor;
        part rainSensor : RainSensor;
        part pipe : Pipe;

        bind waterIn = pipe.inlet;
        bind forecastIn = controller.forecastIn;

        interface moistureLink : MoistureInterface connect moistureSensor.measurement to controller.moistureIn;
        interface rainLink : RainInterface connect rainSensor.measurement to controller.rainIn;
        interface valve1Link : ValveCommandInterface connect controller.valve1Out to valve1.control;
        interface valve2Link : ValveCommandInterface connect controller.valve2Out to valve2.control;
        interface pipe1Link : WaterInterface connect pipe.outlet1 to valve1.inlet;
        interface pipe2Link : WaterInterface connect pipe.outlet2 to valve2.inlet;
    }

    part garden {
        part waterSupply : WaterSupply;
        part weatherService : WeatherService;
        part sprinkler : SprinklerSystem;

        interface supplyLink : WaterInterface connect waterSupply.outlet to sprinkler.waterIn;
        interface forecastLink : ForecastInterface connect weatherService.forecastOut to sprinkler.forecastIn;
    }
}
