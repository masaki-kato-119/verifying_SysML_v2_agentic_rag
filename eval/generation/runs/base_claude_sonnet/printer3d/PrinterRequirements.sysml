package PrinterRequirements {
    import PrinterDefs::*;
    import PrinterStructure::*;
    import PrinterBehavior::*;
    import ScalarValues::*;

    requirement def NozzleTemperatureHold {
        doc /* ノズル温度は設定値 ±3 degC に保つ。 */
        attribute actualTemp : Real;
        attribute setTemp : Real;
        require constraint {
            actualTemp <= setTemp + 3 and actualTemp >= setTemp - 3
        }
    }

    requirement def HeatUpTime {
        doc /* 加熱完了まで 5 分以内。 */
        attribute heatUpSeconds : Real;
        require constraint { heatUpSeconds <= 300 }
    }

    requirement def LayerPitchRange {
        doc /* 積層ピッチは 0.1〜0.3 mm。 */
        attribute pitch : Real;
        require constraint { pitch >= 0.1 and pitch <= 0.3 }
    }

    requirement nozzleTempReq : NozzleTemperatureHold {
        subject printer : Printer3D;
        attribute :>> actualTemp = printer.nozzleTemperature;
        attribute :>> setTemp = 200;
    }

    requirement heatUpReq : HeatUpTime {
        subject printer : Printer3D;
        attribute :>> heatUpSeconds = 240;
    }

    requirement pitchReq : LayerPitchRange {
        subject printer : Printer3D;
        attribute :>> pitch = printer.layerPitch;
    }

    // ---- 充足 ----
    part satisfactionContext {
        satisfy requirement nozzleTempReq by PrinterStructure::printerContext.printer;
        satisfy requirement pitchReq by PrinterStructure::printerContext.printer;
    }

    // ---- 検証 ----
    verification def HeatUpTimeTest {
        subject printer : Printer3D;
        objective {
            verify heatUpReq;
        }
    }

    part verificationContext {
        perform action dummyVerify;
        verify heatUpReq;
    }
}
