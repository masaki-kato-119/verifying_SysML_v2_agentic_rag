package WaterPlantCalculations {
    private import ScalarValues::*;

    calc def RequiredFiltrationArea {
        doc /* 必要ろ過面積 [m^2] = 処理能力 [m^3/日] / ろ過速度 [m/日] */
        in capacity : Real;
        in filtrationRate : Real;
        return area : Real = capacity / filtrationRate;
    }
}
