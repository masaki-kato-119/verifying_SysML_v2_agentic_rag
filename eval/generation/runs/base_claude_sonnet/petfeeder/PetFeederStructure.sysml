package PetFeederStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    attribute def Command {
        attribute portionGrams : MassValue;
    }

    attribute def Notification {
        attribute message : String;
    }

    attribute def Measurement {
        attribute weight : MassValue;
    }

    port def CommandPort {
        out item command : Command;
        in item notification : Notification;
    }

    port def MeasurementPort {
        out item measurement : Measurement;
    }

    interface def FeedingInterface {
        end phoneSide : CommandPort;
        end controllerSide : ~CommandPort;
    }

    interface def SensingInterface {
        end sensorSide : MeasurementPort;
        end controllerSide : ~MeasurementPort;
    }

    part def FoodTank {
        attribute tankCapacity : MassValue;
    }

    part def MeteringScrew;
    part def Motor;

    part def WeightSensor {
        port measurementOut : MeasurementPort;
    }

    part def Controller {
        port phonePort : ~CommandPort;
        port sensorPort : ~MeasurementPort;
    }

    part def Camera;

    part def Smartphone {
        port feederPort : CommandPort;
    }

    part def PetFeeder {
        attribute portionPerFeeding : MassValue;

        part foodTank : FoodTank;
        part meteringScrew : MeteringScrew;
        part motor : Motor;
        part weightSensor : WeightSensor;
        part controller : Controller;
        part camera : Camera;

        interface sensing : SensingInterface connect
            sensorSide ::> weightSensor.measurementOut to
            controllerSide ::> controller.sensorPort;
    }

    part def PetFeedingSystem {
        part feeder : PetFeeder;
        part ownerPhone : Smartphone;

        interface feeding : FeedingInterface connect
            phoneSide ::> ownerPhone.feederPort to
            controllerSide ::> feeder.controller.phonePort;
    }
}
