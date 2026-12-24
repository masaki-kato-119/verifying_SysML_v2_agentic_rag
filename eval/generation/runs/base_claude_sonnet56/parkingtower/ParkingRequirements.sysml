package ParkingRequirements {
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import ParkingStructure::*;

    requirement def RetrievalTimeRequirement {
        doc /* 出庫の平均時間は 120 s 以下とする。 */
        subject tower : ParkingTower;
        require constraint { tower.averageHandlingTime <= 120 [s] }
    }
    requirement def PersonSafetyRequirement {
        doc /* 入出庫口に人がいるときは装置を動かさない。 */
        subject tower : ParkingTower;
        require constraint { not (tower.personAtGate and tower.equipmentMoving) }
    }
    requirement def VehicleMassRequirement {
        doc /* 最大車両質量 2000 kg に耐える。 */
        subject tower : ParkingTower;
        require constraint { tower.maxVehicleMass >= 2000 [kg] }
    }

    requirement <'REQ-001'> retrievalTimeRequirement : RetrievalTimeRequirement;
    requirement <'REQ-002'> personSafetyRequirement : PersonSafetyRequirement;
    requirement <'REQ-003'> vehicleMassRequirement : VehicleMassRequirement;

    satisfy retrievalTimeRequirement by parkingSystem.tower;
    satisfy personSafetyRequirement by parkingSystem.tower;
    satisfy vehicleMassRequirement by parkingSystem.tower;

    verification def RetrievalTimeTest {
        subject tower : ParkingTower;
        objective {
            verify retrievalTimeRequirement;
        }
        return verdict : VerdictKind = PassIf(tower.averageHandlingTime <= 120 [s]);
    }

    verification retrievalTimeTest : RetrievalTimeTest {
        subject tower = parkingSystem.tower;
    }
}
