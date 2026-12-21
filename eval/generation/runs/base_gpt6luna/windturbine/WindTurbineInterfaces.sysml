package WindTurbineInterfaces {
    private import ScalarValues::*;

    port def AnemometerOutputPort {
        out attribute windSpeed_mps : Real;
    }

    port def ControllerWindInputPort {
        in attribute windSpeed_mps : Real;
    }

    port def ControllerPitchOutputPort {
        out attribute pitchAngle_deg : Real;
    }

    port def ActuatorPitchInputPort {
        in attribute pitchAngle_deg : Real;
    }

    port def GeneratorPowerOutputPort {
        out attribute electricalPower_MW : Real;
    }

    port def GridPowerInputPort {
        in attribute electricalPower_MW : Real;
    }

    port def ControllerStatusPort {
        out attribute operatingState : String;
        out attribute measuredWindSpeed_mps : Real;
    }

    port def RemoteStatusInputPort {
        in attribute operatingState : String;
        in attribute measuredWindSpeed_mps : Real;
    }

    port def RemoteCommandOutputPort {
        out attribute startCommand : Boolean;
        out attribute stopCommand : Boolean;
        out attribute powerLimit_MW : Real;
    }

    port def ControllerCommandInputPort {
        in attribute startCommand : Boolean;
        in attribute stopCommand : Boolean;
        in attribute powerLimit_MW : Real;
    }

    interface def WindMeasurementInterface {
        end port sensor : AnemometerOutputPort;
        end port controller : ControllerWindInputPort;
    }

    interface def PitchCommandInterface {
        end port controller : ControllerPitchOutputPort;
        end port actuator : ActuatorPitchInputPort;
    }

    interface def GridPowerInterface {
        end port generator : GeneratorPowerOutputPort;
        end port grid : GridPowerInputPort;
    }

    interface def RemoteStatusInterface {
        end port controller : ControllerStatusPort;
        end port remoteCenter : RemoteStatusInputPort;
    }

    interface def RemoteCommandInterface {
        end port remoteCenter : RemoteCommandOutputPort;
        end port controller : ControllerCommandInputPort;
    }
}
