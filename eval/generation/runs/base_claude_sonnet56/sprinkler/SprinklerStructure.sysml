package SprinklerStructure {
    private import ScalarValues::*;

    item def Water;

    item def MoistureReading {
        attribute moisturePercent : Real;
    }

    item def RainReading {
        attribute raining : Boolean;
    }

    item def ValveCommand {
        attribute open : Boolean;
    }

    item def RainForecast {
        attribute rainExpected : Boolean;
    }

    port def MoisturePort {
        out item reading : MoistureReading;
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
        end port sensorSide : MoisturePort;
        end port controllerSide : ~MoisturePort;
        flow sensorSide.reading to controllerSide.reading;
    }

    interface def RainInterface {
        end port sensorSide : RainPort;
        end port controllerSide : ~RainPort;
        flow sensorSide.reading to controllerSide.reading;
    }

    interface def ValveCommandInterface {
        end port controllerSide : ValveCommandPort;
        end port valveSide : ~ValveCommandPort;
        flow controllerSide.command to valveSide.command;
    }

    interface def ForecastInterface {
        end port serviceSide : ForecastPort;
        end port controllerSide : ~ForecastPort;
        flow serviceSide.forecast to controllerSide.forecast;
    }

    interface def WaterInterface {
        end port upstream : WaterPort;
        end port downstream : ~WaterPort;
        flow upstream.water to downstream.water;
    }

    part def Controller {
        /* 土壌水分のしきい値 [%] */
        attribute moistureThresholdPercent : Real default = 30.0;
        /* 区画あたりの散水時間 [min] */
        attribute wateringDurationMin : Real default = 10.0;

        port moistureIn : ~MoisturePort;
        port rainIn : ~RainPort;
        port forecastIn : ~ForecastPort;
        port valve1Out : ValveCommandPort;
        port valve2Out : ValveCommandPort;
    }

    part def SolenoidValve {
        port commandIn : ~ValveCommandPort;
        port waterIn : ~WaterPort;
        port waterOut : WaterPort;
    }

    part def SoilMoistureSensor {
        port measurementOut : MoisturePort;
    }

    part def RainSensor {
        port measurementOut : RainPort;
    }

    part def Piping {
        port inlet : ~WaterPort;
        port outlet1 : WaterPort;
        port outlet2 : WaterPort;
    }

    part def SprinklerDevice {
        /* 区画あたりの散水量 [L/min] */
        attribute flowRateLPerMin : Real default = 12.0;
        attribute zoneCount : Integer = 2;

        port waterInlet : ~WaterPort;
        port forecastIn : ~ForecastPort;

        part controller : Controller;
        part valve1 : SolenoidValve;
        part valve2 : SolenoidValve;
        part soilSensor : SoilMoistureSensor;
        part rainSensor : RainSensor;
        part piping : Piping;

        bind waterInlet = piping.inlet;
        bind forecastIn = controller.forecastIn;

        interface moistureLink : MoistureInterface
            connect soilSensor.measurementOut to controller.moistureIn;
        interface rainLink : RainInterface
            connect rainSensor.measurementOut to controller.rainIn;
        interface valve1Link : ValveCommandInterface
            connect controller.valve1Out to valve1.commandIn;
        interface valve2Link : ValveCommandInterface
            connect controller.valve2Out to valve2.commandIn;
        interface pipe1 : WaterInterface
            connect piping.outlet1 to valve1.waterIn;
        interface pipe2 : WaterInterface
            connect piping.outlet2 to valve2.waterIn;
    }

    part def WaterSupply {
        port supplyOut : WaterPort;
    }

    part def WeatherForecastService {
        port forecastOut : ForecastPort;
    }

    part def SprinklerContext {
        part device : SprinklerDevice;
        part waterSupply : WaterSupply;
        part weatherService : WeatherForecastService;

        interface supplyLink : WaterInterface
            connect waterSupply.supplyOut to device.waterInlet;
        interface forecastLink : ForecastInterface
            connect weatherService.forecastOut to device.forecastIn;
    }
}
