package TowerDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def OperationInput;
    item def ParkingRequest;
    item def EntryRequest :> ParkingRequest;
    item def ExitRequest :> ParkingRequest;
    item def VehiclePresence;
    item def Detection;
    item def PersonDetected :> Detection;
    item def PersonCleared :> Detection;
    item def DriveCommand;
    item def StatusReport;
    item def Alarm;
    item def OfficeReply;
    item def FaultSignal;
    item def RepairDone;
    item def EntryCompleted;
    item def ExitCompleted;

    port def OperationPort {
        out item operation : OperationInput;
    }
    port def RequestPort {
        out item request : ParkingRequest;
    }
    port def PresencePort {
        out item presence : VehiclePresence;
    }
    port def DetectionPort {
        out item detection : Detection;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def OfficeLinkPort {
        out item status : StatusReport;
        out item alarm : Alarm;
        in item reply : OfficeReply;
    }

    interface def OperationInterface {
        end source : OperationPort;
        end sink : ~OperationPort;
        flow source.operation to sink.operation;
    }
    interface def RequestInterface {
        end source : RequestPort;
        end sink : ~RequestPort;
        flow source.request to sink.request;
    }
    interface def PresenceInterface {
        end source : PresencePort;
        end sink : ~PresencePort;
        flow source.presence to sink.presence;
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
    interface def OfficeInterface {
        end controllerSide : OfficeLinkPort;
        end officeSide : ~OfficeLinkPort;
        flow controllerSide.status to officeSide.status;
        flow controllerSide.alarm to officeSide.alarm;
        flow officeSide.reply to controllerSide.reply;
    }

    calc def HourlyRetrievals {
        doc /* 1 時間に出庫できる台数 = 3600 s / 平均時間 × 同時に動かせる装置の数 */
        in cycleTime : DurationValue;
        in parallelUnits : Natural;
        return : Real = 3600 [s] / cycleTime * parallelUnits;
    }
}
