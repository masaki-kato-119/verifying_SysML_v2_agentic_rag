package ParkingAnalysis {
    import ScalarValues::*;
    import ParkingDefinitions::*;

    // 1 時間に出庫できる台数
    // = 3600 s / 平均時間 [s] × 同時に動かせる装置の数
    calc def RetrievalsPerHour {
        in avgIOTime : Real;              // s
        in parallelUnits : Integer;       // 同時に動かせる装置の数
        return retrievalsPerHour : Real = parallelUnits * 3600 / avgIOTime;
    }

    part def ThroughputStudy {
        attribute avgIOTime : Real = 90;
        attribute parallelUnits : Integer = 2;
        calc throughput : RetrievalsPerHour {
            in avgIOTime = ThroughputStudy::avgIOTime;
            in parallelUnits = ThroughputStudy::parallelUnits;
        }
    }
}
