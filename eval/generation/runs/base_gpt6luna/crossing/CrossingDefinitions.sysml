package CrossingDefinitions {
    public import ScalarValues::*;

    item def DetectionSignal {
        attribute detected : Boolean;
        attribute detectorFault : Boolean;
    }

    item def ActuatorCommand {
        attribute activate : Boolean;
    }

    item def CrossingStatus {
        attribute stateName : String;
        attribute detectorFault : Boolean;
    }

    port def DetectionPort {
        out item detection : DetectionSignal;
    }

    port def CommandPort {
        out item command : ActuatorCommand;
    }

    port def StatusPort {
        out item status : CrossingStatus;
    }

    interface def DetectionInterface {
        end sensor : port DetectionPort;
        end controller : port ~DetectionPort;
    }

    interface def CommandInterface {
        end controller : port CommandPort;
        end actuator : port ~CommandPort;
    }

    interface def StatusInterface {
        end controller : port StatusPort;
        end operationsCenter : port ~StatusPort;
    }
}
