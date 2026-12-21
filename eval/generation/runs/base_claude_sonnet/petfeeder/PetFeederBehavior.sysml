package PetFeederBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import PetFeederStructure::*;

    action def CheckTime {
        in scheduledTime : String;
        out isDue : Boolean;
    }

    action def MeasurePortion {
        in portionGrams : MassValue;
        out targetMass : MassValue;
    }

    action def DispenseFood {
        in targetMass : MassValue;
        out dispensedMass : MassValue;
    }

    action def MeasureLeftover {
        in dispensedMass : MassValue;
        out leftoverMass : MassValue;
    }

    action def NotifyOwner {
        in leftoverMass : MassValue;
        out notification : Notification;
    }

    action def ScheduledFeeding {
        in scheduledTime : String;
        in portionGrams : MassValue;
        out notification : Notification;

        action checkTime : CheckTime {
            in scheduledTime;
        }
        action measurePortion : MeasurePortion {
            in portionGrams;
        }
        action dispense : DispenseFood;
        action measureLeftover : MeasureLeftover;
        action notifyOwner : NotifyOwner {
            out notification;
        }

        bind checkTime.scheduledTime = scheduledTime;
        bind measurePortion.portionGrams = portionGrams;
        flow measurePortion.targetMass to dispense.targetMass;
        flow dispense.dispensedMass to measureLeftover.dispensedMass;
        flow measureLeftover.leftoverMass to notifyOwner.leftoverMass;
        bind notifyOwner.notification = notification;

        first checkTime then measurePortion;
        first measurePortion then dispense;
        first dispense then measureLeftover;
        first measureLeftover then notifyOwner;
    }

    part feederSystem : PetFeeder {
        perform action scheduledFeeding : ScheduledFeeding;
    }

    part controllerAssignment : Controller {
        perform feederSystem.scheduledFeeding;
    }

    calc def DaysUntilEmpty {
        in tankCapacity : MassValue;
        in portionPerFeeding : MassValue;
        in feedingsPerDay : Real;
        return days : Real = tankCapacity / (portionPerFeeding * feedingsPerDay);
    }

    requirement def TankCapacityRequirement {
        doc /* The food tank shall hold enough food for the feeder to operate for a reasonable number of days. */
        attribute requiredDays : Real;
    }
}
