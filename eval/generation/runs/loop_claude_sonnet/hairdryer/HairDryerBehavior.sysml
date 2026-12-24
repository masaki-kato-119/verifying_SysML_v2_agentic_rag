package HairDryerBehavior {
    private import ISQ::*;
    private import SI::*;
    private import HairDryerStructure::*;

    item def SwitchToOff;
    item def SwitchToCool;
    item def SwitchToHot;

    state def HairDryerStates {
        in attribute temperature : CelsiusTemperatureValue;
        attribute temperatureLimit : CelsiusTemperatureValue default 100 ['°C'];

        entry; then off;
        state off;
        state cool;
        state hot;
        state overheatStop;

        transition offToCool first off accept SwitchToCool then cool;
        transition offToHot first off accept SwitchToHot then hot;
        transition coolToHot first cool accept SwitchToHot then hot;
        transition hotToCool first hot accept SwitchToCool then cool;
        transition coolToOff first cool accept SwitchToOff then off;
        transition hotToOff first hot accept SwitchToOff then off;
        transition coolOverheat first cool if temperature > temperatureLimit then overheatStop;
        transition hotOverheat first hot if temperature > temperatureLimit then overheatStop;
        transition recover first overheatStop if temperature <= temperatureLimit then off;
    }

    requirement def OutletTemperatureRequirement {
        doc /* 吹き出し温度は 100 °C 以下とする。 */
        subject dryer : HairDryer;
        attribute temperatureMax : CelsiusTemperatureValue;
        require constraint { dryer.outletTemperature <= temperatureMax }
    }
    requirement def PowerConsumptionRequirement {
        doc /* 消費電力は 1200 W 以下とする。 */
        subject dryer : HairDryer;
        attribute powerMax : PowerValue;
        require constraint { dryer.powerConsumption <= powerMax }
    }

    requirement <'R-001'> outletTemperatureLimit : OutletTemperatureRequirement {
        subject dryer : HairDryer;
        attribute :>> temperatureMax = 100 ['°C'];
    }
    requirement <'R-002'> powerConsumptionLimit : PowerConsumptionRequirement {
        subject dryer : HairDryer;
        attribute :>> powerMax = 1200 [W];
    }

    satisfy outletTemperatureLimit by environment.hairDryer;
    satisfy powerConsumptionLimit by environment.hairDryer;
}
