package PrinterDefs {
    import ScalarValues::*;

    // ---- 流れるデータ ----
    item def GCodeProgram {
        attribute lineCount : Integer;
    }
    item def DriveCommand {
        attribute targetPosition : Real;   // mm
        attribute feedRate : Real;         // mm/s
    }
    item def Measurement {
        attribute value : Real;
    }
    item def OperationCommand {
        attribute commandName : String;
    }
    item def DisplayInfo {
        attribute message : String;
    }
    item def PowerSupply;
    item def Notification;
    item def Filament;

    // ---- ポート定義 ----
    port def GCodePort {
        out item gcode : GCodeProgram;
    }
    port def GCodeInPort {
        in item gcode : GCodeProgram;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def DriveInPort {
        in item command : DriveCommand;
    }
    port def SensorOutPort {
        out item measurement : Measurement;
    }
    port def SensorInPort {
        in item measurement : Measurement;
    }
    port def UiOutPort {
        out item operation : OperationCommand;
        in item display : DisplayInfo;
    }
    port def UiInPort {
        in item operation : OperationCommand;
        out item display : DisplayInfo;
    }
    port def PowerOutPort {
        out item power : PowerSupply;
    }
    port def PowerInPort {
        in item power : PowerSupply;
    }

    // ---- インタフェース定義 ----
    interface def GCodeLink {
        end source : GCodePort;
        end sink : GCodeInPort;
    }
    interface def DriveLink {
        end controller : DrivePort;
        end actuator : DriveInPort;
    }
    interface def SensorLink {
        end sensor : SensorOutPort;
        end controller : SensorInPort;
    }
    interface def UiLink {
        end panel : UiOutPort;
        end controller : UiInPort;
    }
    interface def PowerLink {
        end supply : PowerOutPort;
        end load : PowerInPort;
    }

    // ---- 部品定義 ----
    part def Frame;

    part def AxisStage {
        attribute travel : Real;           // mm
        port drive : DriveInPort;
    }
    part def XAxisStage :> AxisStage;
    part def YAxisStage :> AxisStage;
    part def ZAxisStage :> AxisStage;

    part def Extruder {
        port drive : DriveInPort;
    }
    part def HotEnd {
        attribute nozzleDiameter : Real;   // mm
        attribute nozzleTemperature : Real; // degC
        port temperature : SensorOutPort;
        port power : PowerInPort;
    }
    part def HeatBed {
        attribute bedTemperature : Real;   // degC
        port temperature : SensorOutPort;
        port power : PowerInPort;
    }
    part def FilamentSensor {
        port reading : SensorOutPort;
    }
    part def ControlBoard {
        port gcodeIn : GCodeInPort;
        port xDrive : DrivePort;
        port yDrive : DrivePort;
        port zDrive : DrivePort;
        port extruderDrive : DrivePort;
        port hotEndSense : SensorInPort;
        port bedSense : SensorInPort;
        port filamentSense : SensorInPort;
        port uiPort : UiInPort;
        port power : PowerInPort;
    }
    part def OperationPanel {
        port ui : UiOutPort;
    }

    // ---- 外部 ----
    part def User;
    part def SlicerSoftware {
        port gcodeOut : GCodePort;
    }
    part def ExternalPower {
        port powerOut : PowerOutPort;
    }

    part def Printer3D {
        attribute buildVolumeX : Real;       // mm
        attribute buildVolumeY : Real;       // mm
        attribute buildVolumeZ : Real;       // mm
        attribute nozzleTemperature : Real;  // degC
        attribute bedTemperature : Real;     // degC
        attribute printSpeed : Real;         // mm/s
        attribute nozzleDiameter : Real;     // mm
        attribute layerPitch : Real;         // mm
    }

    // ---- 状態機械で使うイベント ----
    item def FilamentRunOut;
    item def HeatingDone;
    item def StartPrint;
    item def PauseRequest;
    item def ResumeRequest;
    item def PrintDone;
    item def FaultDetected;
    item def ResetRequest;
}
