package HairdryerBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import HairdryerStructure::*;

    // 状態遷移のトリガー
    item def SwitchToOff;
    item def SwitchToCool;
    item def SwitchToHot;
    item def TemperatureDropped;

    attribute overheatLimit : ThermodynamicTemperatureValue = 100 [SI::'°C'];
    attribute powerLimit : PowerValue = 1200 [W];

    // 状態機械
    state def HairdryerStates {
        attribute outletTemperature : ThermodynamicTemperatureValue;

        entry; then off;

        state off;
        state coolAir;
        state hotAir;
        state overheatStop;

        transition off_to_cool
            first off
            accept SwitchToCool
            then coolAir;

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

        transition hot_to_overheat
            first hotAir
            if outletTemperature > overheatLimit
            then overheatStop;

        transition cool_to_overheat
            first coolAir
            if outletTemperature > overheatLimit
            then overheatStop;

        transition overheat_to_off
            first overheatStop
            accept TemperatureDropped
            if outletTemperature <= overheatLimit
            then off;
    }

    part hairdryerBehavior : HairdryerBody {
        exhibit state dryerStates : HairdryerStates;
    }

    // 制約定義
    constraint def MaxOutletTemperature {
        in outletTemperature : ThermodynamicTemperatureValue;
        in limit : ThermodynamicTemperatureValue;
        outletTemperature <= limit
    }
    constraint def MaxPowerConsumption {
        in consumption : PowerValue;
        in limit : PowerValue;
        consumption <= limit
    }

    // 要求定義
    requirement def OutletTemperatureRequirement {
        doc /* 吹き出し温度は 100 °C 以下であること。 */
        attribute outletTemperature : ThermodynamicTemperatureValue;
        require constraint c1 : MaxOutletTemperature {
            in outletTemperature = OutletTemperatureRequirement::outletTemperature;
            in limit = 100 [SI::'°C'];
        }
    }
    requirement def PowerConsumptionRequirement {
        doc /* 消費電力は 1200 W 以下であること。 */
        attribute consumption : PowerValue;
        require constraint c2 : MaxPowerConsumption {
            in consumption = PowerConsumptionRequirement::consumption;
            in limit = 1200 [W];
        }
    }

    // ID 付きの要求
    requirement <'REQ-001'> outletTemperatureLimit : OutletTemperatureRequirement;
    requirement <'REQ-002'> powerConsumptionLimit : PowerConsumptionRequirement;

    // satisfy
    satisfy requirement outletTemperatureLimit by hairdryerBehavior {
        attribute :>> outletTemperature = hairdryerBehavior.outletTemperature;
    }
    satisfy requirement powerConsumptionLimit by hairdryerBehavior {
        attribute :>> consumption = hairdryerBehavior.heaterPower;
    }
}
