package FeederStructure {
    private import ScalarValues::*;
    private import FeederBehavior::*;

    item def FeedingCommand {
        attribute requestedPortion_g : Real;
    }

    item def FeedingNotification {
        attribute leftoverAmount_g : Real;
    }

    item def WeightMeasurement {
        attribute weight_g : Real;
    }

    port def SmartphonePort {
        out item feedingCommand : FeedingCommand;
        in item feedingNotification : FeedingNotification;
    }

    port def ControllerSmartphonePort {
        in item feedingCommand : FeedingCommand;
        out item feedingNotification : FeedingNotification;
    }

    interface def SmartphoneControllerInterface {
        end smartphone : SmartphonePort;
        end controller : ControllerSmartphonePort;
    }

    port def WeightSensorPort {
        out item measurement : WeightMeasurement;
    }

    port def ControllerWeightSensorPort {
        in item measurement : WeightMeasurement;
    }

    interface def WeightSensorControllerInterface {
        end sensor : WeightSensorPort;
        end controller : ControllerWeightSensorPort;
    }

    part def FoodTank;
    part def MeasuringScrew;
    part def Motor;
    part def WeightSensor {
        port measurementPort : WeightSensorPort;
    }
    part def Camera;

    part def Controller {
        port smartphonePort : ControllerSmartphonePort;
        port weightSensorPort : ControllerWeightSensorPort;

        perform action scheduledFeeding : ScheduledFeeding;
    }

    part def OwnerSmartphone {
        port controlPort : SmartphonePort;
    }

    part def Feeder {
        attribute tankCapacity_kg : Real;
        attribute portionSize_g : Real;

        part foodTank : FoodTank;
        part measuringScrew : MeasuringScrew;
        part motor : Motor;
        part weightSensor : WeightSensor;
        part controller : Controller;
        part camera : Camera;

        interface sensorToController : WeightSensorControllerInterface
            connect weightSensor.measurementPort to controller.weightSensorPort;
    }

    part def FeederArrangement {
        part feeder : Feeder;
        part ownerPhone : OwnerSmartphone;

        interface phoneToController : SmartphoneControllerInterface
            connect ownerPhone.controlPort to feeder.controller.smartphonePort;
    }
}
