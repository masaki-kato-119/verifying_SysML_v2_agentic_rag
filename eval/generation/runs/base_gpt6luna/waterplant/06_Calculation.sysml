package Calculation {
    calc def RequiredFilterArea {
        in attribute treatmentCapacityM3PerDay : Real; // m³/日
        in attribute filtrationRateMPerDay : Real;     // m/日
        out attribute requiredFilterAreaM2 : Real;     // m²

        constraint areaEquation {
            requiredFilterAreaM2 ==
                treatmentCapacityM3PerDay / filtrationRateMPerDay;
        }
    }
}
