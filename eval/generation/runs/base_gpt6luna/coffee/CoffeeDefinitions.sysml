package CoffeeDefinitions {
    import ScalarValues::*;

    item def Water;
    item def GroundCoffee;
    item def Coffee;
    item def ControlCommand;
    item def DisplayStatus;
    item def DriveCommand;
    item def ElectricalPower;
    item def UserInput;

    port def PanelPort {
        out item command : ControlCommand;
        in item display : DisplayStatus;
        in item userInput : UserInput;
    }

    port def ControllerPanelPort {
        in item command : ControlCommand;
        out item display : DisplayStatus;
        out item userInput : UserInput;
    }

    port def DriveOutputPort {
        out item driveCommand : DriveCommand;
    }

    port def DriveInputPort {
        in item driveCommand : DriveCommand;
    }

    port def PowerSourcePort {
        out item power : ElectricalPower;
    }

    port def PowerSinkPort {
        in item power : ElectricalPower;
    }

    port def WaterSourcePort {
        out item water : Water;
    }

    port def WaterSinkPort {
        in item water : Water;
    }

    port def UserPort {
        out item userInput : UserInput;
        in item display : DisplayStatus;
    }

    interface def PanelControlInterface {
        end port panel : PanelPort;
        end port controller : ControllerPanelPort;
    }

    interface def UserPanelInterface {
        end port user : UserPort;
        end port panel : PanelPort;
    }

    interface def DriveInterface {
        end port controller : DriveOutputPort;
        end port actuator : DriveInputPort;
    }

    interface def PowerInterface {
        end port source : PowerSourcePort;
        end port load : PowerSinkPort;
    }

    interface def WaterFeedInterface {
        end port tank : WaterSourcePort;
        end port pump : WaterSinkPort;
    }
}
