package VacuumRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import VacuumDefinitions::*;
    import VacuumStructure::*;
    import VacuumAnalysis::*;

    requirement def SuctionRequirement {
        doc /* The suction power shall be at least 2000 Pa. */
        attribute suctionPower : PressureValue;
        require constraint { suctionPower >= 2000 [Pa] }
    }

    requirement def RuntimeRequirement {
        doc /* One charge shall allow cleaning for at least 90 minutes. */
        attribute runtimeMinutes : ScalarValues::Real;
        require constraint { runtimeMinutes >= 90.0 }
    }

    requirement def CliffStopRequirement {
        doc /* The vacuum shall stop when a drop of 50 mm or more is detected. */
        attribute stopHeightMm : ScalarValues::Real;
        require constraint { stopHeightMm <= 50.0 }
    }

    requirement suctionReq : SuctionRequirement {
        attribute :>> suctionPower = vacuumSystem.vacuum.suctionPower;
    }
    requirement runtimeReq : RuntimeRequirement {
        attribute :>> runtimeMinutes = 100.0;
    }
    requirement cliffReq : CliffStopRequirement {
        attribute :>> stopHeightMm = 50.0;
    }

    satisfy suctionReq by vacuumSystem.vacuum;
    satisfy runtimeReq by vacuumSystem.vacuum;
    satisfy cliffReq by vacuumSystem.vacuum.cliffSensor;

    verification def SuctionTest {
        objective {
            verify suctionReq;
        }
    }

    part suctionTestRig {
        perform action runTest;
    }

    verification suctionVerification : SuctionTest;
}
