package PrinterBehavior {
    private import ScalarValues::*;
    private import PrinterDefinitions::*;

    event def HeatingComplete;
    event def FilamentRunout;
    event def ErrorDetected;
    event def ResumeRequested;
    event def PrintCancelled;

    action def ReadGCode {
        in item program : GCodeProgram;
        out item parsedProgram : GCodeProgram;
    }

    action def HeatNozzleAndBed {
        in item settings : PrintSettings;
        out item ready : ThermalReady;
    }

    action def DepositLayerByLayer {
        in item program : GCodeProgram;
        in item thermalReady : ThermalReady;
        out item object : PrintedObject;
    }

    action def CoolAndNotify {
        in item object : PrintedObject;
        out item notification : PrintNotification;
    }

    action def BuildPart {
        in item gcode : GCodeProgram;
        in item settings : PrintSettings;
        out item completion : PrintNotification;

        action readGCode : ReadGCode;
        action heatNozzleAndBed : HeatNozzleAndBed;
        action depositLayerByLayer : DepositLayerByLayer;
        action coolAndNotify : CoolAndNotify;

        first readGCode;
        then heatNozzleAndBed;
        then depositLayerByLayer;
        then coolAndNotify;

        flow of GCodeProgram from gcode to readGCode.program;
        flow of PrintSettings from settings to heatNozzleAndBed.settings;
        flow of GCodeProgram from readGCode.parsedProgram to depositLayerByLayer.program;
        flow of ThermalReady from heatNozzleAndBed.ready to depositLayerByLayer.thermalReady;
        flow of PrintedObject from depositLayerByLayer.object to coolAndNotify.object;
        flow of PrintNotification from coolAndNotify.notification to completion;
    }

    state def PrinterStateMachine {
        state Idle;
        state Heating;
        state Printing;
        state Paused;
        state Error;

        transition startHeating first Idle then Heating;
        transition heatingComplete first Heating accept HeatingComplete then Printing;
        transition filamentRunout first Printing accept FilamentRunout then Paused;
        transition resumePrinting first Paused accept ResumeRequested then Printing;
        transition printFinished first Printing then Idle;
        transition errorFromIdle first Idle accept ErrorDetected then Error;
        transition errorFromHeating first Heating accept ErrorDetected then Error;
        transition errorFromPrinting first Printing accept ErrorDetected then Error;
        transition errorFromPaused first Paused accept ErrorDetected then Error;
        transition cancelFromPaused first Paused accept PrintCancelled then Idle;
    }
}
