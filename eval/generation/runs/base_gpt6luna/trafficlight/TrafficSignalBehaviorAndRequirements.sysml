package TrafficSignalBehaviorAndRequirements {
    private import ISQ::*;
    private import SI::*;
    private import TrafficSignalStructure::*;

    event def PedestrianButtonPressed;
    event def VehicleBlueTimeElapsed;
    event def VehicleYellowTimeElapsed;
    event def PedestrianWalkTimeElapsed;
    event def PedestrianFlashingComplete;

    state def TrafficControllerStateMachine {
        entry;

        state VehicleGreen;
        state VehicleYellow;
        state VehicleRedPedestrianGreen;
        state PedestrianGreenFlashing;

        transition initialize
            first entry
            then VehicleGreen;

        transition buttonRequestToYellow
            first VehicleGreen
            accept event PedestrianButtonPressed
            then VehicleYellow;

        transition blueTimeToYellow
            first VehicleGreen
            accept event VehicleBlueTimeElapsed
            then VehicleYellow;

        transition yellowToPedestrianGreen
            first VehicleYellow
            accept event VehicleYellowTimeElapsed
            then VehicleRedPedestrianGreen;

        transition pedestrianGreenToFlashing
            first VehicleRedPedestrianGreen
            accept event PedestrianWalkTimeElapsed
            then PedestrianGreenFlashing;

        transition flashingToVehicleGreen
            first PedestrianGreenFlashing
            accept event PedestrianFlashingComplete
            then VehicleGreen;
    }

    requirement def VehicleYellowAtLeast3s {
        subject system : TrafficSignalSystem;
        require constraint vehicleYellowMinimum {
            system.vehicleYellowDuration >= 3 [s];
        }
    }

    requirement def PedestrianGreenAtLeast10s {
        subject system : TrafficSignalSystem;
        require constraint pedestrianGreenMinimum {
            system.pedestrianWalkDuration >= 10 [s];
        }
    }

    part trafficSystemUnderVerification : TrafficSignalSystem {
        state controllerState : TrafficControllerStateMachine;

        satisfy requirement vehicleYellowAtLeast3s : VehicleYellowAtLeast3s;
        satisfy requirement pedestrianGreenAtLeast10s : PedestrianGreenAtLeast10s;
    }
}
