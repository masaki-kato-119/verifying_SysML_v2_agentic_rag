package PetFeederBehavior {
    private import ScalarValues::*;
    private import ISQ::*;

    item def FeedCommand {
        attribute requestedPortion : MassValue;
    }

    item def FeedNotice {
        attribute dispensedMass : MassValue;
        attribute leftoverMass : MassValue;
    }

    item def WeightMeasurement {
        attribute measuredMass : MassValue;
    }

    action def CheckTime {
        in attribute currentTime : DurationValue;
        in attribute scheduledTime : DurationValue;
        out attribute isDue : Boolean = currentTime >= scheduledTime;
    }

    action def MeasurePortion {
        in attribute targetPortion : MassValue;
        out attribute measuredPortion : MassValue;
    }

    action def DispenseFood {
        in attribute amount : MassValue;
        out attribute dispensedMass : MassValue;
    }

    action def MeasureLeftover {
        in attribute dispensedMass : MassValue;
        out attribute reportedDispensedMass : MassValue;
        out attribute leftoverMass : MassValue;
    }

    action def NotifyOwner {
        in attribute dispensedMass : MassValue;
        in attribute leftoverMass : MassValue;
        out item notice : FeedNotice;
    }

    action def ScheduledFeeding {
        in attribute currentTime : DurationValue;
        in attribute scheduledTime : DurationValue;
        in attribute targetPortion : MassValue;
        out item notice : FeedNotice;

        action checkTime : CheckTime;
        action measurePortion : MeasurePortion;
        action dispenseFood : DispenseFood;
        action measureLeftover : MeasureLeftover;
        action notifyOwner : NotifyOwner;

        bind checkTime.currentTime = currentTime;
        bind checkTime.scheduledTime = scheduledTime;
        bind measurePortion.targetPortion = targetPortion;
        bind notice = notifyOwner.notice;

        first start then checkTime;
        first checkTime if checkTime.isDue then measurePortion;
        first measurePortion then dispenseFood;
        first dispenseFood then measureLeftover;
        first measureLeftover then notifyOwner;

        flow from measurePortion.measuredPortion to dispenseFood.amount;
        flow from dispenseFood.dispensedMass to measureLeftover.dispensedMass;
        flow from measureLeftover.reportedDispensedMass to notifyOwner.dispensedMass;
        flow from measureLeftover.leftoverMass to notifyOwner.leftoverMass;
    }

    calc def DaysUntilEmpty {
        in tankCapacity : MassValue;
        in portion : MassValue;
        in feedingsPerDay : Real;
        return days : Real = tankCapacity / (portion * feedingsPerDay);
    }
}
