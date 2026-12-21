package PowerRequirements {
    import PowerDefinitions::*;
    import PowerStructure::*;
    import PowerBehavior::*;

    requirement def MaximumDepthOfDischarge {
        attribute requirementId = "PWR-REQ-001";
        subject system : SpacecraftPowerSystem;
        require constraint dodLimit {
            system.powerSubsystem.maximumDepthOfDischarge <= 30.0;
        }
    }

    requirement def BusVoltageRange {
        attribute requirementId = "PWR-REQ-002";
        subject system : SpacecraftPowerSystem;
        require constraint busVoltageLowerBound {
            system.powerSubsystem.busVoltage >= 26.0;
        }
        require constraint busVoltageUpperBound {
            system.powerSubsystem.busVoltage <= 30.0;
        }
    }

    requirement def MinimumSolarGeneration {
        attribute requirementId = "PWR-REQ-003";
        subject system : SpacecraftPowerSystem;
        require constraint solarGenerationMinimum {
            system.powerSubsystem.solarArray1.ratedPower
                + system.powerSubsystem.solarArray2.ratedPower >= 100.0;
        }
    }

    verification def VerifyBusVoltage {
        subject system : SpacecraftPowerSystem;
        verify requirement busVoltageRequirement : BusVoltageRange;
    }

    part systemUnderTest : SpacecraftPowerSystem {
        satisfy requirement dodRequirement : MaximumDepthOfDischarge;
        satisfy requirement busVoltageRequirement : BusVoltageRange;
        satisfy requirement solarRequirement : MinimumSolarGeneration;

        verification busVoltageCheck : VerifyBusVoltage;
    }

    calc def EclipseBatteryCapacityCalculation {
        doc /* Example sizing: 80 W load for 2 h with a maximum usable depth of discharge of 0.30 yields 533.3 Wh. */
        in attribute averageLoadPower : PowerValue = 80.0;
        in attribute eclipseDuration : Real = 2.0;
        in attribute usableDepthOfDischarge : Real = 0.30;
        out attribute requiredCapacity : EnergyValue =
            averageLoadPower * eclipseDuration / usableDepthOfDischarge;
    }
}
