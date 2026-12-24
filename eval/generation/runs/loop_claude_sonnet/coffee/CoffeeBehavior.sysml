package CoffeeBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import CoffeeDefs::*;

    action def GrindBeans {
        in item beans : CoffeeBeans;
        out item grounds : GroundCoffee;
    }
    action def BoilWater {
        in item water : Water;
        out item hotWater : HotWater;
    }
    action def ExtractCoffee {
        in item grounds : GroundCoffee;
        in item hotWater : HotWater;
        out item coffee : Coffee;
        out item completion : BrewComplete;
    }
    action def NotifyCompletion {
        in item completion : BrewComplete;
        out item notice : DisplayInfo;
    }

    action def BrewCoffee {
        in item beans : CoffeeBeans;
        in item water : Water;
        out item coffee : Coffee;
        out item notice : DisplayInfo;

        first start;
        then action grind : GrindBeans {
            in item :>> beans = BrewCoffee::beans;
        }
        then action boil : BoilWater {
            in item :>> water = BrewCoffee::water;
        }
        then action extract : ExtractCoffee;
        then action notify : NotifyCompletion;
        then done;

        flow grind.grounds to extract.grounds;
        flow boil.hotWater to extract.hotWater;
        flow extract.completion to notify.completion;
        bind coffee = extract.coffee;
        bind notice = notify.notice;
    }

    state def MachineStates {
        in attribute waterVolume : VolumeValue;
        in attribute waterTemperature : CelsiusTemperatureValue;
        attribute minimumWaterVolume : VolumeValue default 0.2 [L];
        attribute readyTemperature : CelsiusTemperatureValue default 92 ['°C'];

        entry; then standby;
        state standby;
        state preheating;
        state brewing;
        state cleaning;
        state error;

        transition requestBrew first standby accept BrewRequest then preheating;
        transition preheated first preheating if waterTemperature >= readyTemperature then brewing;
        transition brewFinished first brewing accept BrewComplete then standby;
        transition requestClean first standby accept CleanRequest then cleaning;
        transition cleanFinished first cleaning accept CleanComplete then standby;
        transition dryWhilePreheating first preheating if waterVolume < minimumWaterVolume then error;
        transition dryWhileBrewing first brewing if waterVolume < minimumWaterVolume then error;
        transition dryWhileCleaning first cleaning if waterVolume < minimumWaterVolume then error;
        transition recover first error accept ResetRequest if waterVolume >= minimumWaterVolume then standby;
    }
}
