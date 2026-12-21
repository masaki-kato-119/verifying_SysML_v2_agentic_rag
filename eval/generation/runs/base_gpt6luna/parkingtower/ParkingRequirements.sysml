package ParkingRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import ParkingDefinitions::*;
    private import ParkingStructure::*;

    requirement def REQ001_ExitTime {
        attribute id : String = "REQ-001";
        subject system : ParkingSystem;
        require constraint {
            system.averageTransactionTime <= 120 [SI::s]
        }
    }

    requirement def REQ002_PersonSafety {
        attribute id : String = "REQ-002";
        subject system : ParkingSystem;
        require constraint {
            if system.vehicleSensor.detection then
                system.lift.drive.command == null
        }
    }

    requirement def REQ003_MaximumVehicleMass {
        attribute id : String = "REQ-003";
        subject system : ParkingSystem;
        require constraint {
            system.maximumVehicleMass >= 2000 [SI::kg]
        }
    }

    part systemUnderTest : ParkingSystem;

    satisfy REQ001_ExitTime by systemUnderTest;
    satisfy REQ002_PersonSafety by systemUnderTest;
    satisfy REQ003_MaximumVehicleMass by systemUnderTest;

    verification def VerifyExitTime {
        subject system : ParkingSystem;
        objective {
            system.averageTransactionTime <= 120 [SI::s]
        }
    }

    verify REQ001_ExitTime by VerifyExitTime;
}
