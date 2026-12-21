package ParkingDefinitions {
    private import ScalarValues::*;
    private import ISQ::*;

    item def EntryRequest;
    item def ExitRequest;
    item def Vehicle;
    item def PersonDetection;
    item def DriveCommand;
    item def ParkingStatus;
    item def Alarm;

    port def OperatorCommandPort {
        out item entryRequest : EntryRequest;
        out item exitRequest : ExitRequest;
    }

    port def ControllerCommandPort {
        in item entryRequest : EntryRequest;
        in item exitRequest : ExitRequest;
    }

    port def SensorDetectionPort {
        out item detection : PersonDetection;
    }

    port def ControllerDetectionPort {
        in item detection : PersonDetection;
    }

    port def DriveCommandOutPort {
        out item command : DriveCommand;
    }

    port def DriveCommandInPort {
        in item command : DriveCommand;
    }

    port def ControllerOfficePort {
        out item status : ParkingStatus;
        in item alarm : Alarm;
    }

    port def OfficeControllerPort {
        in item status : ParkingStatus;
        out item alarm : Alarm;
    }

    interface def OperatorControllerInterface {
        end port operator : OperatorCommandPort;
        end port controller : ControllerCommandPort;
        flow of EntryRequest from operator.entryRequest to controller.entryRequest;
        flow of ExitRequest from operator.exitRequest to controller.exitRequest;
    }

    interface def SensorControllerInterface {
        end port sensor : SensorDetectionPort;
        end port controller : ControllerDetectionPort;
        flow of PersonDetection from sensor.detection to controller.detection;
    }

    interface def ControllerDriveInterface {
        end port controller : DriveCommandOutPort;
        end port equipment : DriveCommandInPort;
        flow of DriveCommand from controller.command to equipment.command;
    }

    interface def ControllerOfficeInterface {
        end port controller : ControllerOfficePort;
        end port office : OfficeControllerPort;
        flow of ParkingStatus from controller.status to office.status;
        flow of Alarm from office.alarm to controller.alarm;
    }
}
