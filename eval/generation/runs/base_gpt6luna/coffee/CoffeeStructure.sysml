package CoffeeStructure {
    import ScalarValues::*;
    private import CoffeeDefinitions::*;
    private import CoffeeBehavior::*;

    part def WaterTank {
        attribute capacity_L : Real;
        attribute remaining_L : Real;
        port waterOut : WaterSourcePort;
    }

    part def Pump {
        port waterIn : WaterSinkPort;
        port driveIn : DriveInputPort;
        perform action pumpWater;
    }

    part def Heater {
        attribute power_W : Real;
        port driveIn : DriveInputPort;
        perform action heatWater : HeatWater;
    }

    part def Grinder {
        port driveIn : DriveInputPort;
        perform action grindBeans : GrindBeans;
    }

    part def ExtractionUnit {
        attribute extractionPressure_bar : Real;
        attribute extractionTemperature_C : Real;
        perform action extractCoffee : ExtractCoffee;
    }

    part def ControlBoard {
        port panelPort : ControllerPanelPort;
        port pumpDrive : DriveOutputPort;
        port heaterDrive : DriveOutputPort;
        port grinderDrive : DriveOutputPort;
    }

    part def OperationPanel {
        port controlPort : PanelPort;
    }

    part def CoffeeMachine {
        attribute mass_kg : Real;
        attribute extractionPressure_bar : Real;
        attribute extractionTemperature_C : Real;

        part waterTank : WaterTank;
        part pump : Pump;
        part heater : Heater;
        part grinder : Grinder;
        part extractionUnit : ExtractionUnit;
        part controlBoard : ControlBoard;
        part operationPanel : OperationPanel;

        port powerIn : PowerSinkPort;

        interface panelConnection : PanelControlInterface
            connect operationPanel.controlPort to controlBoard.panelPort;

        interface pumpDriveConnection : DriveInterface
            connect controlBoard.pumpDrive to pump.driveIn;

        interface heaterDriveConnection : DriveInterface
            connect controlBoard.heaterDrive to heater.driveIn;

        interface grinderDriveConnection : DriveInterface
            connect controlBoard.grinderDrive to grinder.driveIn;

        interface waterFeed : WaterFeedInterface
            connect waterTank.waterOut to pump.waterIn;

        perform action brew : BrewCoffee;
    }

    part def User {
        port userPort : UserPort;
    }

    part def PowerOutlet {
        port powerOut : PowerSourcePort;
    }

    part def CoffeeSystem {
        part user : User;
        part machine : CoffeeMachine;
        part outlet : PowerOutlet;

        interface userPanelConnection : UserPanelInterface
            connect user.userPort to machine.operationPanel.controlPort;

        interface powerConnection : PowerInterface
            connect outlet.powerOut to machine.powerIn;
    }
}
