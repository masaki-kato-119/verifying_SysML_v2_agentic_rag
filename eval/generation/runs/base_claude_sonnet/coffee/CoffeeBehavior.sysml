package CoffeeBehavior {
    import ScalarValues::*;
    import CoffeeDefinitions::*;

    action def GrindBeans {
        in item beans : Beans;
        out item grounds : GroundBeans;
    }

    action def HeatWater {
        in item water : Water;
        in attribute targetTemperatureC : Real;
        out item hotWater : HotWater;
    }

    action def Extract {
        in item grounds : GroundBeans;
        in item hotWater : HotWater;
        out item coffee : Coffee;
    }

    action def NotifyDone {
        in item coffee : Coffee;
        out item notice : Notification;
    }

    action def BrewCoffee {
        in item beans : Beans;
        in item water : Water;
        in attribute targetTemperatureC : Real;
        out item coffee : Coffee;
        out item notice : Notification;

        action grind : GrindBeans;
        action heat : HeatWater;
        action extract : Extract;
        action notify : NotifyDone;

        bind grind.beans = beans;
        bind heat.water = water;
        bind heat.targetTemperatureC = targetTemperatureC;
        bind coffee = extract.coffee;
        bind notice = notify.notice;

        flow of GroundBeans from grind.grounds to extract.grounds;
        flow of HotWater from heat.hotWater to extract.hotWater;
        flow of Coffee from extract.coffee to notify.coffee;

        first start;
        then grind;
        then heat;
        then extract;
        then notify;
        then done;
    }

    state def MachineStates {
        entry action initialize;
        then standby;

        state standby;
        state preheating;
        state brewing;
        state cleaning;
        state error;

        transition toPreheat
            first standby
            accept StartRequest
            then preheating;

        transition toBrewing
            first preheating
            accept PreheatDone
            then brewing;

        transition brewingFinished
            first brewing
            accept BrewDone
            then standby;

        transition toCleaning
            first standby
            accept CleanRequest
            then cleaning;

        transition cleaningFinished
            first cleaning
            accept CleanDone
            then standby;

        transition preheatNoWater
            first preheating
            accept WaterEmpty
            then error;

        transition brewNoWater
            first brewing
            accept WaterEmpty
            then error;

        transition standbyNoWater
            first standby
            accept WaterEmpty
            then error;

        transition errorReset
            first error
            accept ResetRequest
            then standby;
    }
}
