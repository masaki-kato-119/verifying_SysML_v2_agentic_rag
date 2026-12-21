package PowerDefinitions {
    import ScalarValues::*;

    attribute def PowerValue :> Real {
        doc /* Power in watts (W). */
    }

    attribute def EnergyValue :> Real {
        doc /* Energy or capacity in watt-hours (Wh). */
    }

    attribute def VoltageValue :> Real {
        doc /* Voltage in volts (V). */
    }

    attribute def MassValue :> Real {
        doc /* Mass in kilograms (kg). */
    }

    item def ElectricalPower {
        attribute value : PowerValue;
    }

    item def TelemetryPacket {
        attribute batteryVoltage : VoltageValue;
        attribute batteryDepthOfDischarge : Real;
        attribute generatedPower : PowerValue;
    }

    port def PowerOutPort {
        out item power : ElectricalPower;
    }

    port def PowerInPort {
        in item power : ElectricalPower;
    }

    port def PcuBatteryPort {
        out item chargePower : ElectricalPower;
        in item dischargePower : ElectricalPower;
    }

    port def BatteryPcuPort {
        in item chargePower : ElectricalPower;
        out item dischargePower : ElectricalPower;
    }

    port def TelemetryOutPort {
        out item telemetry : TelemetryPacket;
    }

    port def TelemetryInPort {
        in item telemetry : TelemetryPacket;
    }

    interface def GenerationLink {
        end source : PowerOutPort;
        end target : PowerInPort;
        flow of ElectricalPower from source.power to target.power;
    }

    interface def BatteryChargeLink {
        end pcu : PcuBatteryPort;
        end battery : BatteryPcuPort;
        flow of ElectricalPower from pcu.chargePower to battery.chargePower;
        flow of ElectricalPower from battery.dischargePower to pcu.dischargePower;
    }

    interface def LoadPowerLink {
        end source : PowerOutPort;
        end target : PowerInPort;
        flow of ElectricalPower from source.power to target.power;
    }

    interface def TelemetryLink {
        end source : TelemetryOutPort;
        end target : TelemetryInPort;
        flow of TelemetryPacket from source.telemetry to target.telemetry;
    }
}
