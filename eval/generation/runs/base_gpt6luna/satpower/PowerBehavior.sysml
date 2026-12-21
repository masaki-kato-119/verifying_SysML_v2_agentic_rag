package PowerBehavior {
    import PowerDefinitions::*;

    action def MeasureGeneratedPower {
        out attribute measuredPower : PowerValue;
    }

    action def DecideBatteryOperation {
        in attribute availablePower : PowerValue;
        out attribute chargeCommand : PowerValue;
        out attribute dischargeCommand : PowerValue;
    }

    action def DistributePowerToLoads {
        in attribute availablePower : PowerValue;
        out attribute distributedPower : PowerValue;
    }

    action def SendPowerTelemetry {
        in attribute generatedPower : PowerValue;
        in attribute batteryVoltage : VoltageValue;
        in attribute depthOfDischarge : Real;
        out item telemetry : TelemetryPacket;
    }

    action def ManagePower {
        in attribute batteryVoltage : VoltageValue;
        in attribute depthOfDischarge : Real;
        out attribute generatedPower : PowerValue;
        out item telemetry : TelemetryPacket;

        action measure : MeasureGeneratedPower;
        action decide : DecideBatteryOperation;
        action distribute : DistributePowerToLoads;
        action report : SendPowerTelemetry;

        first measure then decide;
        then distribute;
        then report;

        flow generatedPower from measure.measuredPower to decide.availablePower;
        flow generatedPower from measure.measuredPower to distribute.availablePower;
        flow generatedPower from measure.measuredPower to report.generatedPower;
        flow batteryVoltage from ManagePower.batteryVoltage to report.batteryVoltage;
        flow depthOfDischarge from ManagePower.depthOfDischarge to report.depthOfDischarge;
        flow telemetry from report.telemetry to ManagePower.telemetry;
    }

    state def PowerStateMachine {
        in attribute batteryVoltage : VoltageValue;
        in attribute minimumVoltage : VoltageValue;
        in attribute sunlightAvailable : Boolean;

        state DaylightCharging;
        state EclipseDischarging;
        state LowPowerMode;
        state Fault;

        transition eclipseBegins first DaylightCharging then EclipseDischarging;
        transition sunlightReturns first EclipseDischarging then DaylightCharging
            if sunlightAvailable;
        transition batteryLow first EclipseDischarging then LowPowerMode
            if batteryVoltage < minimumVoltage;
        transition batteryRecovers first LowPowerMode then DaylightCharging
            if sunlightAvailable;
        transition powerFault first DaylightCharging then Fault;
        transition dischargeFault first EclipseDischarging then Fault;
    }
}
