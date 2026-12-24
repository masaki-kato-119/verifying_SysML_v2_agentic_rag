package PetFeederBehavior {
    private import ScalarValues::*;
    private import ISQ::*;

    item def FeedCommand;
    item def Notification;
    item def WeightReading {
        attribute weight : MassValue;
    }
    item def Food {
        attribute amount : MassValue;
    }

    action def CheckTime {
        in attribute currentTime : String;
        in attribute scheduledTime : String;
        out attribute isDue : Boolean;
    }
    action def MeasurePortion {
        in attribute isDue : Boolean;
        in attribute portion : MassValue;
        out item food : Food;
    }
    action def DispenseFood {
        in item food : Food;
        out item dispensed : Food;
    }
    action def MeasureLeftover {
        in item dispensed : Food;
        out item reading : WeightReading;
    }
    action def NotifyOwner {
        in item reading : WeightReading;
        out item notification : Notification;
    }

    action def ScheduledFeeding {
        in attribute currentTime : String;
        in attribute scheduledTime : String;
        in attribute portion : MassValue;
        out item notification : Notification;

        first start;
        then action checkTime : CheckTime;
        then action measurePortion : MeasurePortion;
        then action dispense : DispenseFood;
        then action measureLeftover : MeasureLeftover;
        then action notifyOwner : NotifyOwner;
        then done;

        bind checkTime.currentTime = currentTime;
        bind checkTime.scheduledTime = scheduledTime;
        bind measurePortion.portion = portion;
        flow checkTime.isDue to measurePortion.isDue;
        flow measurePortion.food to dispense.food;
        flow dispense.dispensed to measureLeftover.dispensed;
        flow measureLeftover.reading to notifyOwner.reading;
        bind notification = notifyOwner.notification;
    }

    calc def DaysUntilEmpty {
        in tankCapacity : MassValue;
        in portion : MassValue;
        in feedingsPerDay : Real;
        return : Real = tankCapacity / (portion * feedingsPerDay);
    }
}
