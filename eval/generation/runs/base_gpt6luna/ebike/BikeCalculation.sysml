package BikeCalculation {
    private import ScalarValues::*;
    private import BikeStructure::*;

    part def RangeCalculator {
        attribute batteryCapacity_Wh : Real = 500;
        attribute energyConsumption_WhPerKm : Real = 8;
        attribute range_km : Real =
            batteryCapacity_Wh / energyConsumption_WhPerKm;
    }

    part rangeCalculator : RangeCalculator;

    constraint def RangeCalculationConstraint {
        in attribute capacity_Wh : Real;
        in attribute consumption_WhPerKm : Real;
        in attribute result_km : Real;
        result_km == capacity_Wh / consumption_WhPerKm
    }

    constraint rangeCalculation : RangeCalculationConstraint {
        in attribute capacity_Wh = rangeCalculator.batteryCapacity_Wh;
        in attribute consumption_WhPerKm = rangeCalculator.energyConsumption_WhPerKm;
        in attribute result_km = rangeCalculator.range_km;
    }
}
