package FeederBehavior {
    private import ScalarValues::*;

    action def CheckScheduledTime {
        in item currentTime_minOfDay : Real;
        in item scheduledTime_minOfDay : Real;
        out item isScheduled : Boolean;
    }

    action def MeasurePortion {
        in item targetAmount_g : Real;
        out item measuredAmount_g : Real;
    }

    action def DispenseFood {
        in item amount_g : Real;
        out item dispensedAmount_g : Real;
    }

    action def MeasureLeftovers {
        in item dispensedAmount_g : Real;
        out item leftoverAmount_g : Real;
    }

    action def NotifyOwner {
        in item leftoverAmount_g : Real;
    }

    action def ScheduledFeeding {
        in item currentTime_minOfDay : Real;
        in item scheduledTime_minOfDay : Real;
        in item portionAmount_g : Real;
        out item leftoverAmount_g : Real;

        action checkTime : CheckScheduledTime;
        action measurePortion : MeasurePortion;
        action dispenseFood : DispenseFood;
        action measureLeftovers : MeasureLeftovers;
        action notifyOwner : NotifyOwner;

        flow of Real from currentTime_minOfDay to checkTime.currentTime_minOfDay;
        flow of Real from scheduledTime_minOfDay to checkTime.scheduledTime_minOfDay;
        flow of Real from portionAmount_g to measurePortion.targetAmount_g;
        flow of Real from measurePortion.measuredAmount_g to dispenseFood.amount_g;
        flow of Real from dispenseFood.dispensedAmount_g to measureLeftovers.dispensedAmount_g;
        flow of Real from measureLeftovers.leftoverAmount_g to notifyOwner.leftoverAmount_g;
        flow of Real from measureLeftovers.leftoverAmount_g to leftoverAmount_g;

        succession first start
            then checkTime
            then measurePortion
            then dispenseFood
            then measureLeftovers
            then notifyOwner
            then done;
    }

    calc def DaysUntilTankEmpty {
        in tankCapacity_kg : Real;
        in portionSize_g : Real;
        in feedingsPerDay : Real;
        return days : Real =
            tankCapacity_kg * 1000.0 / (portionSize_g * feedingsPerDay);
    }
}
