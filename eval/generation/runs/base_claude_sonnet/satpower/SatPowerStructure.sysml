package SatPowerStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import SatPowerDefs::*;

    part def PowerSubsystem {
        attribute totalMass : ISQ::MassValue;
        attribute totalGeneratedPower : ISQ::PowerValue;
        attribute busVoltage : BusVoltageV;
        attribute depthOfDischarge : DepthOfDischargePct;
        attribute batteryCapacity : BatteryCapacityWh;

        part paddle1 : SolarPaddle;
        part paddle2 : SolarPaddle;
        part battery : Battery;
        part pcu : PowerControlUnit;
        part pdu : PowerDistributionUnit;
        part monitor : PowerMonitor;

        // パドル → PCU（発電電力）
        interface paddle1ToPcu : GenerationInterface connect source ::> paddle1.gen to sink ::> pcu.genIn1;
        interface paddle2ToPcu : GenerationInterface connect source ::> paddle2.gen to sink ::> pcu.genIn2;
        // PCU ⇔ バッテリー（充放電）
        interface pcuToBattery : ChargeInterface connect pcuSide ::> pcu.batteryLink to batterySide ::> battery.charge;
        // PCU → PDU（バス）
        interface pcuToPdu : PowerSupplyInterface connect source ::> pcu.busOut to sink ::> pdu.busIn;

        // 値の関係
        attribute :>> totalGeneratedPower = paddle1.generatedPower + paddle2.generatedPower;
        attribute :>> totalMass = paddle1.mass + paddle2.mass + battery.mass + pcu.mass + pdu.mass + monitor.mass;
        attribute :>> busVoltage = pcu.busVoltage;
        attribute :>> depthOfDischarge = battery.depthOfDischarge;
        attribute :>> batteryCapacity = battery.capacityWh;
    }

    part def Satellite {
        part power : PowerSubsystem;
        part payload : PayloadEquipment;
        part groundStation : GroundStation;

        // PDU → 搭載機器（給電）
        interface pduToPayload : PowerSupplyInterface connect source ::> power.pdu.loadOut to sink ::> payload.powerIn;
        // 電源監視装置 → 地上局（テレメトリ）
        interface monitorToGround : TelemetryInterface connect source ::> power.monitor.tmOut to sink ::> groundStation.tmIn;
    }

    part satellite : Satellite {
        part :>> power {
            part :>> paddle1 {
                attribute :>> mass = 5.0 [kg];
                attribute :>> generatedPower = 60.0 [W];
            }
            part :>> paddle2 {
                attribute :>> mass = 5.0 [kg];
                attribute :>> generatedPower = 60.0 [W];
            }
            part :>> battery {
                attribute :>> capacityWh = 200.0;
                attribute :>> depthOfDischarge = 25.0;
                attribute :>> mass = 2.5 [kg];
            }
            part :>> pcu {
                attribute :>> busVoltage = 28.0;
                attribute :>> mass = 1.2 [kg];
            }
            part :>> pdu {
                attribute :>> busVoltage = 28.0;
                attribute :>> mass = 0.8 [kg];
            }
            part :>> monitor {
                attribute :>> mass = 0.3 [kg];
            }
        }
        part :>> payload {
            attribute :>> consumedPower = 80.0 [W];
        }
    }
}
