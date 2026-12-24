package CoffeeStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import CoffeeDefs::*;
    private import CoffeeBehavior::*;

    part def WaterTank {
        attribute mass : MassValue default 0.4 [kg];
        attribute capacity : VolumeValue default 1.5 [L];
        attribute waterVolume : VolumeValue default 1.0 [L];
        port outlet : WaterPort;
    }
    part def Pump {
        attribute mass : MassValue default 0.5 [kg];
        port inlet : ~WaterPort;
        port drive : ~DrivePort;
    }
    part def Heater {
        attribute mass : MassValue default 0.6 [kg];
        attribute power : PowerValue default 1200 [W];
        attribute waterTemperature : CelsiusTemperatureValue default 20 ['°C'];
        port drive : ~DrivePort;
    }
    part def Grinder {
        attribute mass : MassValue default 0.8 [kg];
        port drive : ~DrivePort;
    }
    part def BrewUnit {
        attribute mass : MassValue default 0.9 [kg];
        attribute extractionPressure : PressureValue default 900000 [Pa];
        attribute extractionTemperature : CelsiusTemperatureValue default 93 ['°C'];
    }
    part def ControlBoard {
        attribute mass : MassValue default 0.2 [kg];
        port panelLink : ~PanelLinkPort;
        port pumpDrive : DrivePort;
        port heaterDrive : DrivePort;
        port grinderDrive : DrivePort;
        port powerIn : ~PowerPort;
    }
    part def OperationPanel {
        attribute mass : MassValue default 0.2 [kg];
        port boardLink : PanelLinkPort;
        port userAccess : ~UserPort;
    }

    part def CoffeeMachine {
        attribute mass : MassValue default 6.0 [kg];
        attribute brewTime : DurationValue default 45 [s];
        attribute standbyPower : PowerValue default 0.8 [W];
        attribute preheatTime : DurationValue =
            PreheatTime(0.2 [L], 73 [K], heater.power);

        port powerInlet : ~PowerPort;
        port userAccess : ~UserPort;

        part tank : WaterTank;
        part pump : Pump;
        part heater : Heater {
            perform brewing.boil;
        }
        part grinder : Grinder {
            perform brewing.grind;
        }
        part brewUnit : BrewUnit {
            perform brewing.extract;
        }
        part board : ControlBoard;
        part panel : OperationPanel {
            perform brewing.notify;
        }

        interface waterLine : WaterSupplyInterface connect tank.outlet to pump.inlet;
        interface panelBus : PanelInterface connect panel.boardLink to board.panelLink;
        interface pumpControl : DriveInterface connect board.pumpDrive to pump.drive;
        interface heaterControl : DriveInterface connect board.heaterDrive to heater.drive;
        interface grinderControl : DriveInterface connect board.grinderDrive to grinder.drive;

        bind powerInlet = board.powerIn;
        bind userAccess = panel.userAccess;

        perform action brewing : BrewCoffee;

        exhibit state modes : MachineStates {
            in attribute :>> waterVolume = tank.waterVolume;
            in attribute :>> waterTemperature = heater.waterTemperature;
        }

    }

    part def User {
        port operationPort : UserPort;
    }
    part def PowerOutlet {
        port supply : PowerPort;
    }

    part coffeeSystem {
        part user : User;
        part outlet : PowerOutlet;
        part machine : CoffeeMachine;

        interface powerFeed : PowerInterface connect outlet.supply to machine.powerInlet;
        interface userOperation : UserInterface connect user.operationPort to machine.userAccess;
    }
}
