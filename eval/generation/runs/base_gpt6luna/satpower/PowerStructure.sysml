package PowerStructure {
    import PowerDefinitions::*;

    part def SolarArray {
        attribute ratedPower : PowerValue;
        attribute mass : MassValue;
        port powerOut : PowerOutPort;
    }

    part def Battery {
        attribute capacity : EnergyValue;
        attribute maximumDepthOfDischarge : Real;
        attribute mass : MassValue;
        port pcuConnection : BatteryPcuPort;
    }

    part def PowerControlUnit {
        attribute mass : MassValue;
        port generationIn : PowerInPort;
        port batteryConnection : PcuBatteryPort;
    }

    part def PowerDistributionUnit {
        attribute mass : MassValue;
        port powerIn : PowerInPort;
        port payloadPowerOut : PowerOutPort;
    }

    part def PowerMonitor {
        attribute mass : MassValue;
        port telemetryOut : TelemetryOutPort;
    }

    part def HostedPayload {
        port powerIn : PowerInPort;
    }

    part def GroundStation {
        port telemetryIn : TelemetryInPort;
    }

    part def PowerSubsystem {
        attribute busVoltage : VoltageValue;
        attribute mass : MassValue;
        attribute maximumDepthOfDischarge : Real;

        part solarArray1 : SolarArray;
        part solarArray2 : SolarArray;
        part battery : Battery;
        part pcu : PowerControlUnit;
        part pdu : PowerDistributionUnit;
        part powerMonitor : PowerMonitor;
    }

    part def SpacecraftPowerSystem {
        attribute mass : MassValue;

        part powerSubsystem : PowerSubsystem;
        ref part payload : HostedPayload;
        ref part groundStation : GroundStation;

        interface solar1ToPcu : GenerationLink
            connect powerSubsystem.solarArray1.powerOut to powerSubsystem.pcu.generationIn;
        interface solar2ToPcu : GenerationLink
            connect powerSubsystem.solarArray2.powerOut to powerSubsystem.pcu.generationIn;
        interface pcuToBattery : BatteryChargeLink
            connect powerSubsystem.pcu.batteryConnection to powerSubsystem.battery.pcuConnection;
        interface pduToPayload : LoadPowerLink
            connect powerSubsystem.pdu.payloadPowerOut to payload.powerIn;
        interface telemetryToGround : TelemetryLink
            connect powerSubsystem.powerMonitor.telemetryOut to groundStation.telemetryIn;
    }
}
