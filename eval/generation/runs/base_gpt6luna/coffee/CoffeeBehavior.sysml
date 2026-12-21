package CoffeeBehavior {
    import ScalarValues::*;
    private import CoffeeDefinitions::*;

    action def GrindBeans {
        in item beans : GroundCoffee;
        out item groundBeans : GroundCoffee;
    }

    action def HeatWater {
        in item water : Water;
        out item hotWater : Water;
    }

    action def ExtractCoffee {
        in item groundBeans : GroundCoffee;
        in item hotWater : Water;
        out item coffee : Coffee;
    }

    action def NotifyExtractionComplete {
        in item coffee : Coffee;
        out item status : DisplayStatus;
    }

    action def BrewCoffee {
        in item beans : GroundCoffee;
        in item water : Water;
        out item coffee : Coffee;
        out item completionStatus : DisplayStatus;

        action grind : GrindBeans;
        action heat : HeatWater;
        action extract : ExtractCoffee;
        action notify : NotifyExtractionComplete;

        flow beans to grind.beans;
        flow water to heat.water;
        flow grind.groundBeans to extract.groundBeans;
        flow heat.hotWater to extract.hotWater;
        flow extract.coffee to notify.coffee;
        flow extract.coffee to coffee;
        flow notify.status to completionStatus;

        first start then grind;
        then heat;
        then extract;
        then notify;
    }
}
