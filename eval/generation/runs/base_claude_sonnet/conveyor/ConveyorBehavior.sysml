package ConveyorBehavior {
    import ScalarValues::*;
    import ConveyorStructure::*;

    // ---- 振る舞い ----
    action def ReadBarcode {
        in item rawLabel : String;
        out item barcode : String;
    }
    action def QueryDestination {
        in item barcode : String;
        out item destination : String;
    }
    action def SwitchGate {
        in item destination : String;
        out item gateCommand : String;
    }

    action def SortParcel {
        in item label : String;
        out item command : String;

        action read : ReadBarcode;
        action query : QueryDestination;
        action switchGate : SwitchGate;

        bind label = read.rawLabel;
        flow readToQuery from read.barcode to query.barcode;
        flow queryToSwitch from query.destination to switchGate.destination;
        bind command = switchGate.gateCommand;

        first start;
        then read;
        then query;
        then switchGate;
        then done;
    }

    // ---- perform による割り当て ----
    part def SortingSystemWithBehavior :> SortingSystem {
        perform action sortParcel : SortParcel;
    }

    // ---- 要求 ----
    requirement def ThroughputRequirement {
        doc /* 仕分けラインの処理能力は 1200 個/時以上であること */
        attribute required : Real = 1200;
        attribute actual : Real;
        require constraint throughputConstraint {
            actual >= required
        }
    }

    requirement <'REQ-001'> minThroughput : ThroughputRequirement {
        doc /* 処理能力 1200 個/時以上 */
    }

    // ---- 充足 ----
    part sortingSystemDesign : SortingSystemWithBehavior {
        satisfy minThroughput by sortingSystemDesign {
            // 設計値を要求の actual に結び付ける
            attribute :>> actual = line.throughput;
        }
    }

    // ---- 検証 ----
    verification def ThroughputVerification {
        subject testTarget : SortingSystem;
        objective {
            verify minThroughput;
        }
        return verdict : VerdictKind;
    }

    verification throughputTest : ThroughputVerification {
        subject testTarget = sortingSystemDesign;
    }
}
