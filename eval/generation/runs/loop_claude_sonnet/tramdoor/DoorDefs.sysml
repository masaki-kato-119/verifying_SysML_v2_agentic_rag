package DoorDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def OpenPermission;
    item def ClosePermission;
    item def ButtonPress;
    item def OpenRequest;
    item def PinchDetected;
    item def DriveCommand;
    item def FullyOpened;
    item def FullyClosed;
    item def Announcement;
    item def LampCommand;
    item def DoorClosedConfirm;
    item def SpeedReport {
        attribute speed : SpeedValue;
    }

    port def PermissionPort {
        out item openPermission : OpenPermission;
        out item closePermission : ClosePermission;
    }
    port def PressPort {
        out item press : ButtonPress;
    }
    port def RequestPort {
        out item request : OpenRequest;
    }
    port def DetectionPort {
        out item detection : PinchDetected;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def PositionPort {
        out item opened : FullyOpened;
        out item closed : FullyClosed;
    }
    port def AnnouncePort {
        out item announcement : Announcement;
    }
    port def LampPort {
        out item lamp : LampCommand;
    }
    port def ConfirmPort {
        out item confirmation : DoorClosedConfirm;
    }
    port def SpeedPort {
        out item report : SpeedReport;
    }

    interface def PermissionInterface {
        end source : PermissionPort;
        end sink : ~PermissionPort;
        flow source.openPermission to sink.openPermission;
        flow source.closePermission to sink.closePermission;
    }
    interface def PressInterface {
        end source : PressPort;
        end sink : ~PressPort;
        flow source.press to sink.press;
    }
    interface def RequestInterface {
        end source : RequestPort;
        end sink : ~RequestPort;
        flow source.request to sink.request;
    }
    interface def DetectionInterface {
        end source : DetectionPort;
        end sink : ~DetectionPort;
        flow source.detection to sink.detection;
    }
    interface def DriveInterface {
        end source : DrivePort;
        end sink : ~DrivePort;
        flow source.command to sink.command;
    }
    interface def PositionInterface {
        end source : PositionPort;
        end sink : ~PositionPort;
        flow source.opened to sink.opened;
        flow source.closed to sink.closed;
    }
    interface def AnnounceInterface {
        end source : AnnouncePort;
        end sink : ~AnnouncePort;
        flow source.announcement to sink.announcement;
    }
    interface def LampInterface {
        end source : LampPort;
        end sink : ~LampPort;
        flow source.lamp to sink.lamp;
    }
    interface def ConfirmInterface {
        end source : ConfirmPort;
        end sink : ~ConfirmPort;
        flow source.confirmation to sink.confirmation;
    }
    interface def SpeedInterface {
        end source : SpeedPort;
        end sink : ~SpeedPort;
        flow source.report to sink.report;
    }

    calc def DwellTime {
        in passengers : Integer;
        in timePerPassenger : DurationValue;
        in doorCount : Integer;
        in openTime : DurationValue;
        in closeTime : DurationValue;
        return : DurationValue = openTime + passengers * timePerPassenger / doorCount + closeTime;
    }
}
