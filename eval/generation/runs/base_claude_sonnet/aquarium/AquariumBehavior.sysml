package AquariumBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import AquariumStructure::*;

    action def MeasureWaterTemperature {
        in item setpoint : TemperatureValue;
        out item measured : TemperatureValue;
    }

    action def ControlHeater {
        in item measured : TemperatureValue;
        in item setpoint : TemperatureValue;
        out item heaterOn : Boolean;
    }

    action def TurnLightOn {
        in item duration : DurationValue;
    }

    action def Feed {
        in item amount : MassValue;
    }

    action def TurnLightOff;

    action def DailyCare {
        in item targetTemperature : TemperatureValue;
        in item lightingDuration : DurationValue;
        in item feedAmount : MassValue;
        out item heaterOn : Boolean;

        first start;
        then action measure : MeasureWaterTemperature {
            in setpoint = DailyCare::targetTemperature;
        }
        then action controlHeater : ControlHeater {
            in setpoint = DailyCare::targetTemperature;
        }
        then action lightOn : TurnLightOn {
            in duration = DailyCare::lightingDuration;
        }
        then action feedFish : Feed {
            in amount = DailyCare::feedAmount;
        }
        then action lightOff : TurnLightOff;
        then done;

        bind controlHeater.measured = measure.measured;
        bind heaterOn = controlHeater.heaterOn;
    }

    // 制御器への割り当て
    part def AssignedController :> Controller {
        perform action dailyCare : DailyCare {
            in targetTemperature = AssignedController::targetTemperature;
            in lightingDuration = AssignedController::lightingDuration;
            in feedAmount = AssignedController::feedAmount;
        }
    }

    // 要求
    requirement def TemperatureKeepingRequirement {
        doc /* 水温を設定値 ±1 °C に保つ */
        attribute setTemperature : TemperatureValue;
        attribute actualTemperature : TemperatureValue;
        attribute tolerance : TemperatureValue = 1 [SI::degC];

        require constraint temperatureWithinTolerance {
            doc /* 実水温と設定水温の差の絶対値が許容差以内 */
            (actualTemperature - setTemperature <= tolerance) and
            (setTemperature - actualTemperature <= tolerance)
        }
    }

    requirement waterTempReq : TemperatureKeepingRequirement {
        doc /* REQ-001: 水温を設定値 ±1 °C に保つ */
        attribute redefines setTemperature;
        attribute redefines actualTemperature;
    }

    part aquariumSystem : AssignedController {
        satisfy waterTempReq by aquariumSystem;
    }
}
