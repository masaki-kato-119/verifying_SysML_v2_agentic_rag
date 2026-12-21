package HairDryerBehaviorRequirements {
    private import ScalarValues::*;
    private import HairDryerStructure::*;

    event def SelectOff;
    event def SelectCool;
    event def SelectWarm;

    state def DryerStateMachine {
        attribute outletTemperature_degC : Real; // °C

        state Off;
        state Fan;
        state Warm;
        state OverheatStop;

        transition initial then Off;

        transition offToFan
            first Off
            accept SelectCool
            then Fan;

        transition offToWarm
            first Off
            accept SelectWarm
            then Warm;

        transition fanToOff
            first Fan
            accept SelectOff
            then Off;

        transition fanToWarm
            first Fan
            accept SelectWarm
            then Warm;

        transition warmToOff
            first Warm
            accept SelectOff
            then Off;

        transition warmToFan
            first Warm
            accept SelectCool
            then Fan;

        transition fanToOverheatStop
            first Fan
            if outletTemperature_degC > 100
            then OverheatStop;

        transition warmToOverheatStop
            first Warm
            if outletTemperature_degC > 100
            then OverheatStop;

        transition overheatStopToOff
            first OverheatStop
            if outletTemperature_degC <= 100
            then Off;
    }

    part def DryerBehavior {
        ref part dryer : HairDryer;
        state operatingState : DryerStateMachine;
    }

    part dryerBehavior : DryerBehavior;

    requirement def <'REQ-001'> OutletTemperatureRequirement {
        subject dryer : HairDryer;
        attribute maximumOutletTemperature_degC : Real = 100;

        require constraint temperatureLimit {
            dryer.outletTemperature_degC <= maximumOutletTemperature_degC;
        }
    }

    requirement def <'REQ-002'> PowerConsumptionRequirement {
        subject dryer : HairDryer;
        attribute maximumPower_W : Real = 1200;

        require constraint powerLimit {
            dryer.heaterOutput_W <= maximumPower_W;
        }
    }

    requirement outletTemperatureReq : OutletTemperatureRequirement {
        subject dryer = dryerBehavior.dryer;
    }

    requirement powerConsumptionReq : PowerConsumptionRequirement {
        subject dryer = dryerBehavior.dryer;
    }

    satisfy outletTemperatureReq by dryerBehavior.dryer;
    satisfy powerConsumptionReq by dryerBehavior.dryer;
}
