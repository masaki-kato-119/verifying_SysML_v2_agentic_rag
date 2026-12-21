package AquariumBehaviorRequirements {
    private import AquariumStructure::Controller;
    private import AquariumStructure::WaterTemperatureSensor;
    private import AquariumStructure::Heater;
    private import AquariumStructure::Lighting;
    private import AquariumStructure::AutomaticFeeder;
    private import AquariumStructure::FiltrationPump;
    private import AquariumStructure::Keeper;
    private import AquariumStructure::SensorToControllerInterface;
    private import AquariumStructure::ControllerToHeaterInterface;
    private import AquariumStructure::ControllerToLightingInterface;
    private import AquariumStructure::ControllerToFeederInterface;

    action def MeasureWaterTemperature {
        out attribute measuredTemperatureC : ScalarValues::Real;
    }

    action def ControlHeater {
        in attribute measuredTemperatureC : ScalarValues::Real;
        in attribute setpointTemperatureC : ScalarValues::Real;
    }

    action def TurnOnLighting {
        in attribute lightingDurationH : ScalarValues::Real;
    }

    action def FeedFish {
        in attribute feedingAmountG : ScalarValues::Real;
    }

    action def TurnOffLighting {
    }

    action def DailyCare {
        in attribute setpointTemperatureC : ScalarValues::Real;
        in attribute lightingDurationH : ScalarValues::Real;
        in attribute feedingAmountG : ScalarValues::Real;
        out attribute measuredTemperatureC : ScalarValues::Real;

        action measure : MeasureWaterTemperature;
        action controlHeater : ControlHeater;
        action turnOnLighting : TurnOnLighting;
        action feedFish : FeedFish;
        action turnOffLighting : TurnOffLighting;

        first measure then controlHeater;
        controlHeater then turnOnLighting;
        turnOnLighting then feedFish;
        feedFish then turnOffLighting;
    }

    requirement def WaterTemperatureRequirement {
        attribute setpointTemperatureC : ScalarValues::Real;
        attribute measuredTemperatureC : ScalarValues::Real;

        require constraint temperatureWithinTolerance {
            measuredTemperatureC >= setpointTemperatureC - 1.0 and
            measuredTemperatureC <= setpointTemperatureC + 1.0
        }
    }

    part def AquariumManagementSystem {
        part controller : Controller {
            attribute setpointTemperatureC : ScalarValues::Real;
            attribute lightingDurationH : ScalarValues::Real;
            attribute feedingAmountG : ScalarValues::Real;

            perform action dailyCare : DailyCare;
        }

        part temperatureSensor : WaterTemperatureSensor;
        part heater : Heater;
        part lighting : Lighting;
        part automaticFeeder : AutomaticFeeder;
        part filtrationPump : FiltrationPump;
        part keeper : Keeper;

        interface sensorMeasurement : SensorToControllerInterface
            connect temperatureSensor.measurement to controller.measurement;
        interface heaterCommand : ControllerToHeaterInterface
            connect controller.heaterCommand to heater.command;
        interface lightingCommand : ControllerToLightingInterface
            connect controller.lightingCommand to lighting.command;
        interface feederCommand : ControllerToFeederInterface
            connect controller.feederCommand to automaticFeeder.command;

        requirement temperatureRequirement : WaterTemperatureRequirement;
        satisfy temperatureRequirement by controller;
    }
}
