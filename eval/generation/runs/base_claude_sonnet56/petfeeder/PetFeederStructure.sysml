package PetFeederStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import PetFeederBehavior::*;

    port def AppPort {
        out item command : FeedCommand;
        in item notice : FeedNotice;
    }

    port def WeightPort {
        out item measurement : WeightMeasurement;
    }

    interface def PhoneControllerInterface {
        end port phone : AppPort;
        end port controller : ~AppPort;

        flow from phone.command to controller.command;
        flow from controller.notice to phone.notice;
    }

    interface def WeightInterface {
        end port sensor : WeightPort;
        end port controller : ~WeightPort;

        flow from sensor.measurement to controller.measurement;
    }

    part def FoodTank {
        attribute tankCapacity : MassValue default = 2.0 [kg];
    }

    part def MeteringScrew;

    part def Motor;

    part def WeightSensor {
        port weightOut : WeightPort;
    }

    part def Controller {
        attribute portionMass : MassValue default = 30.0 [g];
        attribute feedingsPerDay : Natural default = 2;

        port phonePort : ~AppPort;
        port weightIn : ~WeightPort;

        perform action scheduledFeeding : ScheduledFeeding {
            in targetPortion = portionMass;
        }
    }

    part def Camera;

    part def Smartphone {
        port appPort : AppPort;
    }

    part def PetFeeder {
        part foodTank : FoodTank;
        part meteringScrew : MeteringScrew;
        part motor : Motor;
        part weightSensor : WeightSensor;
        part controller : Controller;
        part camera : Camera;

        interface weightLink : WeightInterface
            connect weightSensor.weightOut to controller.weightIn;

        attribute daysUntilEmpty : Real = DaysUntilEmpty(
            foodTank.tankCapacity,
            controller.portionMass,
            controller.feedingsPerDay);
    }

    part def PetFeederContext {
        part petFeeder : PetFeeder;
        part ownerSmartphone : Smartphone;

        interface phoneLink : PhoneControllerInterface
            connect ownerSmartphone.appPort to petFeeder.controller.phonePort;
    }
}
