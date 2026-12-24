package ParkingDefinitions {
    private import ScalarValues::*;
    private import ISQ::*;

    item def EntryRequest;
    item def RetrievalRequest {
        attribute ticketNumber : Natural;
    }
    item def VehicleDetection {
        attribute vehiclePresent : Boolean;
        attribute personPresent : Boolean;
    }
    item def DriveCommand {
        attribute targetPosition : Natural;
    }
    item def StatusReport {
        attribute storedCount : Natural;
    }
    item def Alarm {
        attribute message : String;
    }
    item def OfficeCommand;

    item def PersonDetected;
    item def PersonCleared;
    item def EntryCompleted;
    item def RetrievalCompleted;
    item def FaultOccurred;
    item def FaultReset;

    attribute def PalletDimensions {
        attribute palletLength : LengthValue;
        attribute palletWidth : LengthValue;
        attribute palletHeight : LengthValue;
    }

    port def RequestPort {
        out item entryRequest : EntryRequest;
        out item retrievalRequest : RetrievalRequest;
    }
    port def DetectionPort {
        out item detection : VehicleDetection;
    }
    port def DrivePort {
        out item command : DriveCommand;
    }
    port def MonitoringPort {
        out item status : StatusReport;
        out item alarm : Alarm;
        in item officeCommand : OfficeCommand;
    }

    interface def RequestInterface {
        end port panelEnd : RequestPort;
        end port controllerEnd : ~RequestPort;
        flow of EntryRequest from panelEnd.entryRequest to controllerEnd.entryRequest;
        flow of RetrievalRequest from panelEnd.retrievalRequest to controllerEnd.retrievalRequest;
    }
    interface def DetectionInterface {
        end port sensorEnd : DetectionPort;
        end port controllerEnd : ~DetectionPort;
        flow of VehicleDetection from sensorEnd.detection to controllerEnd.detection;
    }
    interface def DriveInterface {
        end port controllerEnd : DrivePort;
        end port deviceEnd : ~DrivePort;
        flow of DriveCommand from controllerEnd.command to deviceEnd.command;
    }
    interface def MonitoringInterface {
        end port controllerEnd : MonitoringPort;
        end port officeEnd : ~MonitoringPort;
        flow of StatusReport from controllerEnd.status to officeEnd.status;
        flow of Alarm from controllerEnd.alarm to officeEnd.alarm;
        flow of OfficeCommand from officeEnd.officeCommand to controllerEnd.officeCommand;
    }
}
