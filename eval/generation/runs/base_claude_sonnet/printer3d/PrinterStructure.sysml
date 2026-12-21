package PrinterStructure {
    import PrinterDefs::*;

    part printerContext {
        part user : User;
        part slicer : SlicerSoftware;
        part externalPower : ExternalPower;

        part printer : Printer3D {
            attribute :>> buildVolumeX = 220;
            attribute :>> buildVolumeY = 220;
            attribute :>> buildVolumeZ = 250;
            attribute :>> nozzleTemperature = 200;
            attribute :>> bedTemperature = 60;
            attribute :>> printSpeed = 60;
            attribute :>> nozzleDiameter = 0.4;
            attribute :>> layerPitch = 0.2;

            part frame : Frame;
            part xStage : XAxisStage;
            part yStage : YAxisStage;
            part zStage : ZAxisStage;
            part extruder : Extruder;
            part hotEnd : HotEnd;
            part heatBed : HeatBed;
            part filamentSensor : FilamentSensor;
            part controlBoard : ControlBoard;
            part panel : OperationPanel;

            // 制御基板 -> 各軸・押出機の駆動指令
            interface xLink : DriveLink connect controller ::> controlBoard.xDrive to actuator ::> xStage.drive;
            interface yLink : DriveLink connect controller ::> controlBoard.yDrive to actuator ::> yStage.drive;
            interface zLink : DriveLink connect controller ::> controlBoard.zDrive to actuator ::> zStage.drive;
            interface extLink : DriveLink connect controller ::> controlBoard.extruderDrive to actuator ::> extruder.drive;

            // センサー -> 制御基板の計測値
            interface hotEndLink : SensorLink connect sensor ::> hotEnd.temperature to controller ::> controlBoard.hotEndSense;
            interface bedLink : SensorLink connect sensor ::> heatBed.temperature to controller ::> controlBoard.bedSense;
            interface filamentLink : SensorLink connect sensor ::> filamentSensor.reading to controller ::> controlBoard.filamentSense;

            // 操作画面 <-> 制御基板
            interface uiLink : UiLink connect panel ::> panel.ui to controller ::> controlBoard.uiPort;
        }

        // スライサー -> 制御基板の G コード
        interface gcodeLink : GCodeLink connect source ::> slicer.gcodeOut to sink ::> printer.controlBoard.gcodeIn;

        // 電源
        interface powerToBoard : PowerLink connect supply ::> externalPower.powerOut to load ::> printer.controlBoard.power;
    }
}
