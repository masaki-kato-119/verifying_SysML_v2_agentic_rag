package CoffeeStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import CoffeeDefinitions::*;
    import CoffeeBehavior::*;

    part coffeeSystem {
        part user : User;
        part outlet : PowerOutlet;

        part machine : CoffeeMachine {
            attribute :>> mass = 6.5 [kg];

            part tank : WaterTank {
                attribute :>> mass = 0.6 [kg];
                attribute :>> tankCapacityL = 1.5;
            }

            part pump : Pump {
                attribute :>> mass = 0.4 [kg];
            }

            part heater : Heater {
                attribute :>> mass = 0.3 [kg];
                attribute :>> heaterPower = 1400 [W];
                perform action heatWater : HeatWater;
            }

            part grinder : Grinder {
                attribute :>> mass = 0.8 [kg];
                perform action grindBeans : GrindBeans;
            }

            part extraction : ExtractionUnit {
                attribute :>> mass = 1.2 [kg];
                attribute :>> extractionPressureBar = 9.0;
                attribute :>> extractionTemperatureC = 93.0;
                perform action extractCoffee : Extract;
            }

            part board : ControlBoard {
                attribute :>> mass = 0.2 [kg];
                perform action notifyDone : NotifyDone;
            }

            part panel : OperationPanel {
                attribute :>> mass = 0.3 [kg];
            }

            perform action brew : BrewCoffee;

            // operation panel <-> control board
            interface panelLink : PanelLink connect panel.toBoard to board.fromPanel;

            // control board -> actuators
            interface pumpLink : DriveLink connect board.pumpDrive to pump.driveIn;
            interface heaterLink : DriveLink connect board.heaterDrive to heater.driveIn;
            interface grinderLink : DriveLink connect board.grinderDrive to grinder.driveIn;

            // tank -> pump
            interface waterLink : WaterLink connect tank.waterOut to pump.waterIn;
        }

        // outlet -> machine
        interface powerLink : PowerLink connect outlet.powerOut to machine.powerIn;
    }
}
