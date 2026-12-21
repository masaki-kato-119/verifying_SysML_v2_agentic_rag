package ParkingRequirements {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import ParkingDefinitions::*;
    import ParkingStructure::*;
    import ParkingBehavior::*;
    import ParkingAnalysis::*;

    requirement def RetrievalTimeRequirement {
        doc /* 出庫の平均時間は 120 s 以下であること。 */
        attribute avgRetrievalTime : Real;   // s
        attribute limit : Real = 120;        // s
        require constraint { avgRetrievalTime <= limit }
    }

    requirement def PersonSafetyRequirement {
        doc /* 入出庫口に人がいるときは装置を動かさないこと。 */
        attribute personDetected : Boolean;
        attribute devicesRunning : Boolean;
        require constraint { personDetected implies not devicesRunning }
    }

    requirement def MaxMassRequirement {
        doc /* 最大車両質量 2000 kg に耐えること。 */
        attribute maxVehicleMass : MassValue;
        attribute requiredMass : MassValue = 2000 [kg];
        require constraint { maxVehicleMass >= requiredMass }
    }

    requirement retrievalTime : RetrievalTimeRequirement {
        subject tower : ParkingSystem;
        attribute :>> avgRetrievalTime = tower.avgIOTime;
    }
    requirement personSafety : PersonSafetyRequirement {
        subject tower : ParkingSystem;
    }
    requirement maxMass : MaxMassRequirement {
        subject tower : ParkingSystem;
        attribute :>> maxVehicleMass = tower.maxVehicleMass;
    }

    // ---- satisfy ----
    part tower : StatefulTower {
        attribute :>> avgIOTime = 90;
        attribute :>> maxVehicleMass = 2000 [kg];
        attribute :>> capacity = 40;
    }

    satisfy retrievalTime by tower;
    satisfy personSafety by tower;
    satisfy maxMass by tower;

    // ---- 検証 ----
    verification def MassLoadTest {
        subject testTower : ParkingSystem;
        objective {
            verify requirement maxMass;
        }
        action applyLoad;
        action measureDeflection;
        first applyLoad then measureDeflection;
        return verdict : VerdictKind = VerdictKind::pass;
    }

    part loadTestRig {
        perform action massTest : MassLoadTest;
    }
}
