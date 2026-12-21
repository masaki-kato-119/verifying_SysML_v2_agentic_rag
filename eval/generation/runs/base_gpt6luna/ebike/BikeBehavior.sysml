package BikeBehavior {
    private import ScalarValues::*;

    action def MeasurePedalAndSpeed {
        in attribute pedalForce_N : Real;
        in attribute speed_kmh : Real;
        out attribute measuredPedalForce_N : Real;
        out attribute measuredSpeed_kmh : Real;
    }

    action def DetermineAssistRatio {
        in attribute measuredPedalForce_N : Real;
        in attribute measuredSpeed_kmh : Real;
        out attribute assistRatio : Real;
    }

    action def ControlMotorOutput {
        in attribute assistRatio : Real;
        in attribute measuredPedalForce_N : Real;
        out attribute motorPower_W : Real;
    }

    action def DisplayBatteryRemaining {
        in attribute batteryCapacity_Wh : Real;
        in attribute consumedEnergy_Wh : Real;
        out attribute remainingCapacity_Wh : Real;
    }

    action def AssistRide {
        in attribute pedalForce_N : Real;
        in attribute speed_kmh : Real;
        in attribute batteryCapacity_Wh : Real;
        in attribute consumedEnergy_Wh : Real;
        out attribute assistRatio : Real;
        out attribute motorPower_W : Real;
        out attribute remainingCapacity_Wh : Real;

        action measure : MeasurePedalAndSpeed;
        action chooseRatio : DetermineAssistRatio;
        action controlMotor : ControlMotorOutput;
        action showRemaining : DisplayBatteryRemaining;

        flow pedalForce_N to measure.pedalForce_N;
        flow speed_kmh to measure.speed_kmh;
        flow measure.measuredPedalForce_N to chooseRatio.measuredPedalForce_N;
        flow measure.measuredSpeed_kmh to chooseRatio.measuredSpeed_kmh;
        flow chooseRatio.assistRatio to controlMotor.assistRatio;
        flow measure.measuredPedalForce_N to controlMotor.measuredPedalForce_N;
        flow chooseRatio.assistRatio to assistRatio;
        flow controlMotor.motorPower_W to motorPower_W;
        flow batteryCapacity_Wh to showRemaining.batteryCapacity_Wh;
        flow consumedEnergy_Wh to showRemaining.consumedEnergy_Wh;
        flow showRemaining.remainingCapacity_Wh to remainingCapacity_Wh;

        succession flow measure then chooseRatio;
        succession flow chooseRatio then controlMotor;
        succession flow controlMotor then showRemaining;
    }
}
