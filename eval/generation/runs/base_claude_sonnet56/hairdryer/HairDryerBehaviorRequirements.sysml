package HairDryerBehaviorRequirements {
    private import ScalarValues::Real;
    private import SI::W;
    private import HairDryerStructure::*;

    attribute def SwitchToOff;
    attribute def SwitchToCool;
    attribute def SwitchToHot;

    part def ControlledHairDryer :> HairDryer {
        exhibit state operation {
            entry;
            then off;

            state off;
            state coolAir;
            state hotAir;
            state overheatStop;

            transition off_to_cool
                first off
                accept SwitchToCool
                then coolAir;

            transition off_to_hot
                first off
                accept SwitchToHot
                then hotAir;

            transition cool_to_hot
                first coolAir
                accept SwitchToHot
                then hotAir;

            transition hot_to_cool
                first hotAir
                accept SwitchToCool
                then coolAir;

            transition cool_to_off
                first coolAir
                accept SwitchToOff
                then off;

            transition hot_to_off
                first hotAir
                accept SwitchToOff
                then off;

            transition cool_to_overheat
                first coolAir
                accept when outletTemperature > 100.0
                then overheatStop;

            transition hot_to_overheat
                first hotAir
                accept when outletTemperature > 100.0
                then overheatStop;

            transition overheat_to_off
                first overheatStop
                accept when outletTemperature <= 100.0
                then off;
        }
    }

    requirement def OutletTemperatureLimit {
        doc /* 吹き出し温度は 100 °C 以下 */

        subject dryer : HairDryer;

        require constraint { dryer.outletTemperature <= 100.0 }
    }

    requirement def PowerConsumptionLimit {
        doc /* 消費電力は 1200 W 以下 */

        subject dryer : HairDryer;

        require constraint { dryer.powerConsumption <= 1200 [W] }
    }

    requirement <'REQ-001'> outletTemperatureRequirement : OutletTemperatureLimit;
    requirement <'REQ-002'> powerConsumptionRequirement : PowerConsumptionLimit;

    part dryerSystem : DryerSystem {
        part :>> dryer : ControlledHairDryer;
    }

    satisfy outletTemperatureRequirement by dryerSystem.dryer;
    satisfy powerConsumptionRequirement by dryerSystem.dryer;
}
