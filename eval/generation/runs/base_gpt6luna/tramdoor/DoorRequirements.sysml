package DoorRequirements {
    import ScalarValues::*;

    requirement def PinchForceRequirement {
        attribute detectionForce_N : Real;
        require constraint forceLimit {
            detectionForce_N <= 150.0
        }
    }

    requirement def ClosingTimeRequirement {
        attribute closingTime_s : Real;
        require constraint closingTimeLimit {
            closingTime_s <= 4.0
        }
    }

    requirement def MovingTrainInterlockRequirement {
        attribute speed_kmh : Real;
        attribute openPermitGranted : Boolean;
        require constraint movingTrainInterlock {
            not (speed_kmh > 3.0 and openPermitGranted)
        }
    }

    verification def PinchForceVerification {
        in attribute measuredForce_N : Real;
        objective {
            measuredForce_N <= 150.0
        }
    }
}
