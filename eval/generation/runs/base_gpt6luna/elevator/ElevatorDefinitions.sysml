package ElevatorDefinitions {
    private import ScalarValues::*;

    item def CallRequest {
        attribute floorNumber : Integer;
    }

    item def SpeedCommand {
        attribute speedMps : Real;
    }

    item def DoorCommand {
        attribute open : Boolean;
    }

    item def StatusReport {
        attribute currentFloor : Integer;
        attribute speedMps : Real;
        attribute doorOpen : Boolean;
        attribute emergencyStopActive : Boolean;
    }

    item def UserInteraction {
        attribute requestedFloor : Integer;
    }

    port def CallRequestPort {
        in item request : CallRequest;
    }

    port def SpeedCommandPort {
        out item command : SpeedCommand;
    }

    port def DoorCommandPort {
        out item command : DoorCommand;
    }

    port def StatusPort {
        in item status : StatusReport;
        out item status : StatusReport;
    }

    port def UserInteractionPort {
        in item interaction : UserInteraction;
        out item interaction : UserInteraction;
    }

    interface def CallInterface {
        end port caller : CallRequestPort;
        end port controller : CallRequestPort;
    }

    interface def SpeedCommandInterface {
        end port controller : SpeedCommandPort;
        end port hoist : SpeedCommandPort;
    }

    interface def DoorCommandInterface {
        end port controller : DoorCommandPort;
        end port door : DoorCommandPort;
    }

    interface def StatusInterface {
        end port elevator : StatusPort;
        end port monitoringCenter : StatusPort;
    }

    interface def UserInteractionInterface {
        end port user : UserInteractionPort;
        end port control : UserInteractionPort;
    }
}package ElevatorStates {
    private import ScalarValues::*;

    state def CarStateMachine {
        attribute speedMps : Real;
        attribute ratedSpeedMps : Real;
        attribute atTargetFloor : Boolean;
        attribute overspeedDetected : Boolean;

        state stopped;
        state movingUp;
        state movingDown;
        state doorOpen;
        state emergencyStop;

        transition startUp
            first stopped
            if (not atTargetFloor)
            then movingUp;

        transition startDown
            first stopped
            if (not atTargetFloor)
            then movingDown;

        transition arriveFromUp
            first movingUp
            if atTargetFloor
            then doorOpen;

        transition arriveFromDown
            first movingDown
            if atTargetFloor
            then doorOpen;

        transition overspeedFromUp
            first movingUp
            if overspeedDetected
            then emergencyStop;

        transition overspeedFromDown
            first movingDown
            if overspeedDetected
            then emergencyStop;

        transition closeDoor
            first doorOpen
            then stopped;
    }
}package ElevatorBehavior {
    private import ScalarValues::*;
    private import ElevatorDefinitions::*;

    action def ReceiveCall {
        in item call : CallRequest;
        out item acceptedCall : CallRequest;
    }

    action def DetermineDestination {
        in item call : CallRequest;
        in item currentFloor : Integer;
        out item destinationFloor : Integer;
    }

    action def MoveCar {
        in item destinationFloor : Integer;
        out item arrivalFloor : Integer;
    }

    action def OperateDoor {
        in item arrivalFloor : Integer;
        out item completed : Boolean;
    }

    action def RespondToCall {
        in item call : CallRequest;
        in item currentFloor : Integer;
        out item destinationFloor : Integer;
        out item completed : Boolean;

        action receiveCall : ReceiveCall;
        then action determineDestination : DetermineDestination;
        then action moveCar : MoveCar;
        then action operateDoor : OperateDoor;

        flow call to receiveCall.call;
        flow receiveCall.acceptedCall to determineDestination.call;
        flow currentFloor to determineDestination.currentFloor;
        flow determineDestination.destinationFloor to moveCar.destinationFloor;
        flow determineDestination.destinationFloor to destinationFloor;
        flow moveCar.arrivalFloor to operateDoor.arrivalFloor;
        flow operateDoor.completed to completed;
    }
}package ElevatorStructure {
    private import ScalarValues::*;
    private import ElevatorDefinitions::*;
    private import ElevatorBehavior::*;
    private import ElevatorStates::*;

    part def ElevatorUser {
        port interaction : UserInteractionPort;
    }

    part def BuildingMonitoringCenter {
        port status : StatusPort;
    }

    part def FloorCallButton {
        port callPort : CallRequestPort;
        port userPort : UserInteractionPort;
    }

    part def CabinControlPanel {
        port callPort : CallRequestPort;
        port userPort : UserInteractionPort;
    }

    part def HoistingMachine {
        attribute motorPowerKW : Real;
        port speedInput : SpeedCommandPort;
    }

    part def DoorDevice {
        port commandInput : DoorCommandPort;
    }

    part def ElevatorCar {
        attribute ratedCapacityPersons : Integer;
        attribute loadCapacityKg : Real;
        attribute landingErrorMm : Real;
        port callInput : CallRequestPort;
        state carState : CarStateMachine;
        perform action respondToCall : RespondToCall;
    }

    part def ControlPanel {
        port callInput : CallRequestPort;
        port speedOutput : SpeedCommandPort;
        port doorOutput : DoorCommandPort;
        port status : StatusPort;
    }

    part def EmergencyStopDevice;

    part def ElevatorSystem {
        attribute ratedCapacityPersons : Integer;
        attribute loadCapacityKg : Real;
        attribute ratedSpeedMps : Real;
        attribute motorPowerKW : Real;
        attribute floorCount : Integer;

        part car : ElevatorCar;
        part hoistingMachine : HoistingMachine;
        part controlPanel : ControlPanel;
        part doorDevice : DoorDevice;
        part cabinControlPanel : CabinControlPanel;
        part floorCallButtons : FloorCallButton[1..*];
        part emergencyStopDevice : EmergencyStopDevice;
        part user : ElevatorUser;
        part monitoringCenter : BuildingMonitoringCenter;

        interface cabinCallLink : CallInterface
            connect cabinControlPanel.callPort to controlPanel.callInput;

        interface floorCallLink : CallInterface
            connect floorCallButtons.callPort to controlPanel.callInput;

        interface carCallLink : CallInterface
            connect controlPanel.callInput to car.callInput;

        interface speedLink : SpeedCommandInterface
            connect controlPanel.speedOutput to hoistingMachine.speedInput;

        interface doorLink : DoorCommandInterface
            connect controlPanel.doorOutput to doorDevice.commandInput;

        interface monitoringLink : StatusInterface
            connect controlPanel.status to monitoringCenter.status;

        interface userCabinLink : UserInteractionInterface
            connect user.interaction to cabinControlPanel.userPort;

        interface userFloorLink : UserInteractionInterface
            connect user.interaction to floorCallButtons.userPort;
    }

    part elevator : ElevatorSystem;
}package ElevatorRequirements {
    private import ScalarValues::*;
    private import ElevatorStructure::*;

    requirement def LoadCapacityRequirement {
        subject elevator : ElevatorSystem;
        require constraint {
            elevator.loadCapacityKg <= 1000.0
        }
    }

    requirement def RatedSpeedRequirement {
        subject elevator : ElevatorSystem;
        require constraint {
            elevator.ratedSpeedMps <= 1.75
        }
    }

    requirement def LandingAccuracyRequirement {
        subject elevator : ElevatorSystem;
        require constraint {
            elevator.car.landingErrorMm <= 10.0
        }
    }

    requirement <'REQ-001'> loadCapacityRequirement : LoadCapacityRequirement;
    requirement <'REQ-002'> ratedSpeedRequirement : RatedSpeedRequirement;
    requirement <'REQ-003'> landingAccuracyRequirement : LandingAccuracyRequirement;

    verification def VerifyLandingAccuracy {
        subject elevator : ElevatorSystem;
        attribute measuredLandingErrorMm : Real;
        require constraint {
            measuredLandingErrorMm <= 10.0
        }
    }

    verification <'VER-003'> landingAccuracyVerification : VerifyLandingAccuracy;

    satisfy loadCapacityRequirement by elevator;
    satisfy ratedSpeedRequirement by elevator;
    satisfy landingAccuracyRequirement by elevator;
    verify landingAccuracyRequirement by landingAccuracyVerification;
}package ElevatorCalculation {
    private import ScalarValues::*;

    calc def InterFloorTravelTime {
        in distanceM : Real;
        in speedMps : Real;
        return travelTimeS : Real = distanceM / speedMps;
    }

    calc interFloorTravelTimeExample : InterFloorTravelTime {
        in distanceM = 3.5;
        in speedMps = 1.75;
    }
}
