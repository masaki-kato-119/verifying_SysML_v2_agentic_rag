package CoffeeDefinitions {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- items flowing through ports / actions ----
    item def Beans;
    item def GroundBeans;
    item def Water;
    item def HotWater;
    item def Coffee;
    item def Notification;
    item def BrewCommand;
    item def DisplayInfo;
    item def DriveCommand;
    item def ElectricPower;

    // ---- events for the state machine ----
    item def StartRequest;
    item def PreheatDone;
    item def BrewDone;
    item def CleanRequest;
    item def CleanDone;
    item def WaterEmpty;
    item def ResetRequest;

    // ---- ports ----
    port def PanelPort {
        out item command : BrewCommand;
        in item display : DisplayInfo;
    }

    port def DriveOutPort {
        out item drive : DriveCommand;
    }

    port def DriveInPort {
        in item drive : DriveCommand;
    }

    port def PowerOutPort {
        out item power : ElectricPower;
    }

    port def PowerInPort {
        in item power : ElectricPower;
    }

    port def WaterOutPort {
        out item water : Water;
    }

    port def WaterInPort {
        in item water : Water;
    }

    // ---- interfaces ----
    interface def PanelLink {
        end panelSide : PanelPort;
        end boardSide : ~PanelPort;
    }

    interface def DriveLink {
        end source : DriveOutPort;
        end target : DriveInPort;
    }

    interface def PowerLink {
        end source : PowerOutPort;
        end target : PowerInPort;
    }

    interface def WaterLink {
        end source : WaterOutPort;
        end target : WaterInPort;
    }

    // ---- part definitions ----
    part def WaterTank {
        attribute mass :> ISQ::mass;
        attribute tankCapacityL : Real;
        port waterOut : WaterOutPort;
    }

    part def Pump {
        attribute mass :> ISQ::mass;
        port waterIn : WaterInPort;
        port driveIn : DriveInPort;
    }

    part def Heater {
        attribute mass :> ISQ::mass;
        attribute heaterPower :> ISQ::power;
        port driveIn : DriveInPort;
    }

    part def Grinder {
        attribute mass :> ISQ::mass;
        port driveIn : DriveInPort;
    }

    part def ExtractionUnit {
        attribute mass :> ISQ::mass;
        attribute extractionPressureBar : Real;
        attribute extractionTemperatureC : Real;
    }

    part def ControlBoard {
        attribute mass :> ISQ::mass;
        port fromPanel : ~PanelPort;
        port pumpDrive : DriveOutPort;
        port heaterDrive : DriveOutPort;
        port grinderDrive : DriveOutPort;
    }

    part def OperationPanel {
        attribute mass :> ISQ::mass;
        port toBoard : PanelPort;
    }

    part def CoffeeMachine {
        attribute mass :> ISQ::mass;
        port powerIn : PowerInPort;
    }

    part def User;

    part def PowerOutlet {
        port powerOut : PowerOutPort;
    }
}
