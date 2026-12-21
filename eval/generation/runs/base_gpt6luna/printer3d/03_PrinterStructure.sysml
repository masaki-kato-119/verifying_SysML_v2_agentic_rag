package PrinterStructure {
    private import ScalarValues::*;
    private import PrinterDefinitions::*;
    private import PrinterBehavior::*;

    part def Frame;

    part def XAxisStage {
        port drive : DriveCommandInPort;
    }

    part def YAxisStage {
        port drive : DriveCommandInPort;
    }

    part def ZAxisStage {
        port drive : DriveCommandInPort;
    }

    part def Extruder {
        port drive : DriveCommandInPort;
    }

    part def Hotend;

    part def HeatedBed;

    part def FilamentSensor {
        port measurement : MeasurementOutPort;
    }

    part def ControlBoard {
        port gcode : GCodeInPort;
        port xDrive : DriveCommandOutPort;
        port yDrive : DriveCommandOutPort;
        port zDrive : DriveCommandOutPort;
        port extruderDrive : DriveCommandOutPort;
        port sensorInput : MeasurementInPort;
        port panel : ControllerPanelPort;
    }

    part def OperatorScreen {
        port user : PanelUserPort;
        port controller : PanelControllerPort;
    }

    part def Printer {
        attribute buildWidth_mm : Real;
        attribute buildDepth_mm : Real;
        attribute buildHeight_mm : Real;
        attribute nozzleTemperature_degC : Real;
        attribute bedTemperature_degC : Real;
        attribute printSpeed_mm_per_s : Real;
        attribute nozzleDiameter_mm : Real;

        port power : PowerInPort;

        part frame : Frame;
        part xAxis : XAxisStage;
        part yAxis : YAxisStage;
        part zAxis : ZAxisStage;
        part extruder : Extruder;
        part hotend : Hotend;
        part heatedBed : HeatedBed;
        part filamentSensor : FilamentSensor;
        part controlBoard : ControlBoard;
        part operatorScreen : OperatorScreen;

        interface xAxisControl : DriveCommandInterface
            connect controlBoard.xDrive to xAxis.drive;
        interface yAxisControl : DriveCommandInterface
            connect controlBoard.yDrive to yAxis.drive;
        interface zAxisControl : DriveCommandInterface
            connect controlBoard.zDrive to zAxis.drive;
        interface extruderControl : DriveCommandInterface
            connect controlBoard.extruderDrive to extruder.drive;
        interface filamentMeasurement : MeasurementInterface
            connect filamentSensor.measurement to controlBoard.sensorInput;
        interface screenControl : PanelControllerInterface
            connect operatorScreen.controller to controlBoard.panel;

        perform buildPart : BuildPart;
        state lifecycle : PrinterStateMachine;
    }

    part def User {
        port interface : UserPanelPort;
    }

    part def SlicerSoftware {
        port gcode : GCodeOutPort;
    }

    part def PowerSupply {
        port output : PowerOutPort;
    }

    part def PrinterSystem {
        part printer : Printer;
        part user : User;
        part slicer : SlicerSoftware;
        part powerSupply : PowerSupply;

        interface slicedGCode : GCodeInterface
            connect slicer.gcode to printer.controlBoard.gcode;
        interface operatorInteraction : PanelUserInterface
            connect printer.operatorScreen.user to user.interface;
        interface printerPower : PowerInterface
            connect powerSupply.output to printer.power;
    }
}
