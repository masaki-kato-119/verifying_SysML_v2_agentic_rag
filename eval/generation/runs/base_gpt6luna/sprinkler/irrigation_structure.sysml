package IrrigationStructure {
    private import ScalarValues::*;

    port def SoilMoistureOutputPort {
        out item moisture : Real;
    }

    port def SoilMoistureInputPort {
        in item moisture : Real;
    }

    port def RainMeasurementOutputPort {
        out item rainDetected : Boolean;
    }

    port def RainMeasurementInputPort {
        in item rainDetected : Boolean;
    }

    port def ForecastOutputPort {
        out item precipitationForecast : Real;
    }

    port def ForecastInputPort {
        in item precipitationForecast : Real;
    }

    port def ValveCommandOutputPort {
        out item openCommand : Boolean;
    }

    port def ValveCommandInputPort {
        in item openCommand : Boolean;
    }

    port def WaterPort;

    interface def SoilMoistureMeasurement {
        end sensor : SoilMoistureOutputPort;
        end controller : SoilMoistureInputPort;
    }

    interface def RainMeasurement {
        end sensor : RainMeasurementOutputPort;
        end controller : RainMeasurementInputPort;
    }

    interface def PrecipitationForecast {
        end service : ForecastOutputPort;
        end controller : ForecastInputPort;
    }

    interface def ValveCommand {
        end controller : ValveCommandOutputPort;
        end valve : ValveCommandInputPort;
    }

    part def SoilMoistureSensor {
        port measurement : SoilMoistureOutputPort;
    }

    part def RainSensor {
        port measurement : RainMeasurementOutputPort;
    }

    part def SolenoidValve {
        port command : ValveCommandInputPort;
        port waterIn : WaterPort;
    }

    part def IrrigationController {
        port soilMoisture : SoilMoistureInputPort;
        port rainMeasurement : RainMeasurementInputPort;
        port forecast : ForecastInputPort;
        port valve1Command : ValveCommandOutputPort;
        port valve2Command : ValveCommandOutputPort;
    }

    part def WaterSupply {
        port outlet : WaterPort;
    }

    part def Piping {
        port inlet : WaterPort;
        port outlet : WaterPort;
    }

    part def WeatherForecastService {
        port forecast : ForecastOutputPort;
    }

    part def IrrigationSystem {
        attribute wateringRate : Real;       // 散水量 [L/min]
        attribute wateringDuration : Real;   // 散水時間 [min]
        attribute soilMoistureThreshold : Real; // 土壌水分しきい値 [%]
        attribute waterPerCycle : Real = wateringRate * wateringDuration * 2; // [L]、区画数は2

        part controller : IrrigationController;
        part valve1 : SolenoidValve;
        part valve2 : SolenoidValve;
        part soilSensor : SoilMoistureSensor;
        part rainSensor : RainSensor;
        part piping : Piping;
        part waterSupply : WaterSupply;
        part weatherService : WeatherForecastService;

        interface soilMoistureLink : SoilMoistureMeasurement
            connect soilSensor.measurement to controller.soilMoisture;
        interface rainMeasurementLink : RainMeasurement
            connect rainSensor.measurement to controller.rainMeasurement;
        interface forecastLink : PrecipitationForecast
            connect weatherService.forecast to controller.forecast;
        interface valve1CommandLink : ValveCommand
            connect controller.valve1Command to valve1.command;
        interface valve2CommandLink : ValveCommand
            connect controller.valve2Command to valve2.command;

        connect waterSupply.outlet to piping.inlet;
        connect piping.outlet to valve1.waterIn;
        connect piping.outlet to valve2.waterIn;
    }
}
