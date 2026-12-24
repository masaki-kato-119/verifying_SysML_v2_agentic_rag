package PetFeederStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import PetFeederBehavior::*;

    port def PhonePort {
        in item command : FeedCommand;
        out item notification : Notification;
    }
    port def MeasurementPort {
        out item reading : WeightReading;
    }

    interface def PhoneInterface {
        end phone : ~PhonePort;
        end device : PhonePort;
        flow phone.command to device.command;
        flow device.notification to phone.notification;
    }
    interface def MeasurementInterface {
        end source : MeasurementPort;
        end sink : ~MeasurementPort;
        flow source.reading to sink.reading;
    }

    part def FoodTank {
        attribute capacity : MassValue;
    }
    part def MeteringScrew;
    part def Motor;
    part def WeightSensor {
        port measurement : MeasurementPort;
    }
    part def Controller {
        port phoneLink : PhonePort;
        port measurement : ~MeasurementPort;
        perform action feeding : ScheduledFeeding;
    }
    part def Camera;
    part def Smartphone {
        port feederLink : ~PhonePort;
    }

    part def PetFeeder {
        attribute portionAmount : MassValue default 30 [g];
        attribute feedingsPerDay : Real default 2.0;
        port phoneLink : PhonePort;

        part tank : FoodTank {
            attribute :>> capacity = 2 [kg];
        }
        part screw : MeteringScrew;
        part motor : Motor;
        part weightSensor : WeightSensor;
        part controller : Controller;
        part camera : Camera;

        attribute daysUntilEmpty : Real = DaysUntilEmpty(tank.capacity, portionAmount, feedingsPerDay);

        bind phoneLink = controller.phoneLink;
        interface measurementLine : MeasurementInterface connect weightSensor.measurement to controller.measurement;
    }

    part feederSystem {
        part feeder : PetFeeder;
        part ownerPhone : Smartphone;
        interface phoneLine : PhoneInterface connect ownerPhone.feederLink to feeder.phoneLink;
    }
}
