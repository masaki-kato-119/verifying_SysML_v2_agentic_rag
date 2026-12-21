package PrinterDefinitions {
    private import ScalarValues::*;

    item def GCodeProgram;
    item def DriveCommand;
    item def SensorMeasurement;
    item def OperationCommand;
    item def StatusDisplay;
    item def PowerFeed;
    item def PrintSettings;
    item def ThermalReady;
    item def PrintedObject;
    item def PrintNotification;

    port def GCodeOutPort {
        out item program : GCodeProgram;
    }

    port def GCodeInPort {
        in item program : GCodeProgram;
    }

    port def DriveCommandOutPort {
        out item command : DriveCommand;
    }

    port def DriveCommandInPort {
        in item command : DriveCommand;
    }

    port def MeasurementOutPort {
        out item measurement : SensorMeasurement;
    }

    port def MeasurementInPort {
        in item measurement : SensorMeasurement;
    }

    port def PanelUserPort {
        in item display : StatusDisplay;
        out item operation : OperationCommand;
    }

    port def UserPanelPort {
        out item display : StatusDisplay;
        in item operation : OperationCommand;
    }

    port def PanelControllerPort {
        in item display : StatusDisplay;
        out item operation : OperationCommand;
    }

    port def ControllerPanelPort {
        out item display : StatusDisplay;
        in item operation : OperationCommand;
    }

    port def PowerOutPort {
        out item power : PowerFeed;
    }

    port def PowerInPort {
        in item power : PowerFeed;
    }

    interface def GCodeInterface {
        end source : GCodeOutPort;
        end target : GCodeInPort;
        flow of GCodeProgram from source.program to target.program;
    }

    interface def DriveCommandInterface {
        end source : DriveCommandOutPort;
        end target : DriveCommandInPort;
        flow of DriveCommand from source.command to target.command;
    }

    interface def MeasurementInterface {
        end source : MeasurementOutPort;
        end target : MeasurementInPort;
        flow of SensorMeasurement from source.measurement to target.measurement;
    }

    interface def PanelUserInterface {
        end panel : PanelUserPort;
        end user : UserPanelPort;
        flow of OperationCommand from user.operation to panel.operation;
        flow of StatusDisplay from panel.display to user.display;
    }

    interface def PanelControllerInterface {
        end panel : PanelControllerPort;
        end controller : ControllerPanelPort;
        flow of OperationCommand from panel.operation to controller.operation;
        flow of StatusDisplay from controller.display to panel.display;
    }

    interface def PowerInterface {
        end source : PowerOutPort;
        end target : PowerInPort;
        flow of PowerFeed from source.power to target.power;
    }
}
