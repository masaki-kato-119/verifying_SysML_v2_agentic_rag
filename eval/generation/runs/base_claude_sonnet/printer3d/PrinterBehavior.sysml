package PrinterBehavior {
    import PrinterDefs::*;
    import PrinterStructure::*;
    import ScalarValues::*;

    // ---- アクション ----
    action def LoadGCode {
        in gcode : GCodeProgram;
        out program : GCodeProgram;
    }
    action def HeatNozzleAndBed {
        in targetNozzle : Real;
        in targetBed : Real;
        out ready : Boolean;
    }
    action def PrintLayers {
        in program : GCodeProgram;
        in layerPitch : Real;
        out printedLayers : Integer;
    }
    action def CoolAndNotify {
        in printedLayers : Integer;
        out notice : Notification;
    }

    action def PrintPart {
        in gcode : GCodeProgram;
        in targetNozzle : Real;
        in targetBed : Real;
        in layerPitch : Real;
        out notice : Notification;

        action load : LoadGCode {
            in gcode;
        }
        action heat : HeatNozzleAndBed {
            in targetNozzle;
            in targetBed;
        }
        action layers : PrintLayers {
            in layerPitch;
        }
        action finish : CoolAndNotify {
            out notice;
        }

        bind load.gcode = gcode;
        bind heat.targetNozzle = targetNozzle;
        bind heat.targetBed = targetBed;
        bind layers.layerPitch = layerPitch;
        bind finish.notice = notice;

        first start;
        then load;
        flow load.program to layers.program;
        flow layers.printedLayers to finish.printedLayers;
        then heat;
        then layers;
        then finish;
        then done;
    }

    // ---- perform による割り当て ----
    part printerBehavior : Printer3D {
        perform action printPart : PrintPart;
    }

    // ---- 状態機械 ----
    state def PrinterStates {
        entry action initialize;
        then state standby;

        state standby;
        state heating;
        state printing;
        state paused;
        state error;

        transition standby_to_heating
            first standby
            accept StartPrint
            then heating;

        transition heating_to_printing
            first heating
            accept HeatingDone
            then printing;

        transition printing_to_paused
            first printing
            accept FilamentRunOut
            then paused;

        transition printing_to_paused_by_user
            first printing
            accept PauseRequest
            then paused;

        transition paused_to_printing
            first paused
            accept ResumeRequest
            then printing;

        transition printing_to_standby
            first printing
            accept PrintDone
            then standby;

        transition heating_to_error
            first heating
            accept FaultDetected
            then error;

        transition printing_to_error
            first printing
            accept FaultDetected
            then error;

        transition error_to_standby
            first error
            accept ResetRequest
            then standby;
    }

    part printerStateHolder : Printer3D {
        exhibit state states : PrinterStates;
    }

    // ---- 計算 ----
    // 印刷時間 [s] = 造形体積 [mm^3] / 押出量 [mm^3/s]
    // 押出量 = ノズル径 x 積層ピッチ x 印刷速度（概算）
    calc def PrintTimeCalc {
        in buildVolume : Real;      // mm^3
        in nozzleDiameter : Real;   // mm
        in layerPitch : Real;       // mm
        in printSpeed : Real;       // mm/s
        calc extrusionRate : Real = nozzleDiameter * layerPitch * printSpeed;
        return printTime : Real = buildVolume / extrusionRate;
    }
}
