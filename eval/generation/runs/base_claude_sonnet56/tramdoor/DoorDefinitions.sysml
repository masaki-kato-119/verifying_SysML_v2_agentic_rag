package DoorDefinitions {
    private import ScalarValues::*;

    item def DoorPermission {
        attribute openPermitted : Boolean;
        attribute closePermitted : Boolean;
    }
    item def ButtonRequest;
    item def PinchDetection {
        attribute detected : Boolean;
    }
    item def DriveCommand {
        attribute openDirection : Boolean;
    }
    item def DoorClosedConfirmation {
        attribute allClosed : Boolean;
    }

    item def StopConfirmation;
    item def DoorOpened;
    item def BoardingCompleted;
    item def ClosingNotice;
    item def DoorClosed;

    attribute def OpenRequest;
    attribute def CloseRequest;
    attribute def FullyOpened;
    attribute def FullyClosed;
    attribute def ObstacleDetected;

    port def PermissionPort {
        out item permission : DoorPermission;
    }
    port def ButtonPort {
        out item request : ButtonRequest;
    }
    port def PinchPort {
        out item detection : PinchDetection;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def DoorClosedPort {
        out item confirmation : DoorClosedConfirmation;
    }

    interface def PermissionInterface {
        end port source : PermissionPort;
        end port target : ~PermissionPort;
        flow source.permission to target.permission;
    }
    interface def ButtonInterface {
        end port source : ButtonPort;
        end port target : ~ButtonPort;
        flow source.request to target.request;
    }
    interface def PinchInterface {
        end port source : PinchPort;
        end port target : ~PinchPort;
        flow source.detection to target.detection;
    }
    interface def DriveInterface {
        end port source : DrivePort;
        end port target : ~DrivePort;
        flow source.command to target.command;
    }
    interface def DoorClosedInterface {
        end port source : DoorClosedPort;
        end port target : ~DoorClosedPort;
        flow source.confirmation to target.confirmation;
    }
}
