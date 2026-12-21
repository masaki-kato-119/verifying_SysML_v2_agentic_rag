package Requirements {
    requirement def TreatedWaterTurbidityRequirement {
        attribute treatedWaterTurbidityDegree : Real; // 度
        require constraint turbidityLimit {
            treatedWaterTurbidityDegree <= 0.1;
        }
    }

    requirement def ResidualChlorineRequirement {
        attribute residualChlorineMgPerL : Real; // mg/L
        require constraint residualChlorineRange {
            residualChlorineMgPerL >= 0.1 and residualChlorineMgPerL <= 1.0;
        }
    }

    requirement def TreatmentCapacityRequirement {
        attribute treatmentCapacityM3PerDay : Real; // m³/日
        require constraint minimumCapacity {
            treatmentCapacityM3PerDay >= 5000.0;
        }
    }

    verification def TurbidityVerification {
        doc /* 浄水出口の濁度計の測定値を確認し、上限値以下であることを検証する。 */
    }
}
