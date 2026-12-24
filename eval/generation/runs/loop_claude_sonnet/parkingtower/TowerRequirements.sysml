package TowerRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import TowerStructure::*;

    requirement def RetrievalTimeRequirement {
        doc /* 出庫の平均時間は上限以下とする。 */
        subject tower : ParkingTower;
        attribute timeLimit : DurationValue;
        require constraint { tower.averageCycleTime <= timeLimit }
    }
    requirement def PersonSafetyRequirement {
        doc /* 入出庫口に人がいるときは装置を動かさない。 */
        subject tower : ParkingTower;
        require constraint { not (tower.personAtGate and tower.deviceMoving) }
    }
    requirement def VehicleMassRequirement {
        doc /* 最大車両質量に耐える。 */
        subject tower : ParkingTower;
        attribute requiredMass : MassValue;
        require constraint { tower.maxVehicleMass >= requiredMass }
    }

    requirement <'R-001'> retrievalTime : RetrievalTimeRequirement {
        subject tower : ParkingTower;
        attribute :>> timeLimit = 120 [s];
    }
    requirement <'R-002'> personSafety : PersonSafetyRequirement {
        subject tower : ParkingTower;
    }
    requirement <'R-003'> vehicleMass : VehicleMassRequirement {
        subject tower : ParkingTower;
        attribute :>> requiredMass = 2000 [kg];
    }

    satisfy retrievalTime by parkingContext.tower;
    satisfy personSafety by parkingContext.tower;
    satisfy vehicleMass by parkingContext.tower;

    verification def RetrievalTimeTest {
        subject tower : ParkingTower;
        objective {
            verify retrievalTime;
        }
        return verdict : VerdictKind = PassIf(tower.averageCycleTime <= retrievalTime.timeLimit);
    }
    verification retrievalTimeTest : RetrievalTimeTest {
        subject tower = parkingContext.tower;
    }
}
