package CrossingCalculations {
    public import ScalarValues::*;

    calc def RequiredDetectionDistance {
        in attribute maximumTrainSpeed : Real;
        in attribute warningToBarrierCompletion : Real;
        return attribute requiredDetectionDistance : Real =
            maximumTrainSpeed * warningToBarrierCompletion;
    }
}
