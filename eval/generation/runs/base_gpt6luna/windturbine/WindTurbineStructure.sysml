package WindTurbineStructure {
    private import ScalarValues::*;
    private import WindTurbineInterfaces::*;
    private import WindTurbineBehavior::*;
    private import WindTurbineCalculations::*;
    private import WindTurbineStates::*;

    part def Blade {
        attribute bladeLength_m : Real;
    }

    part def Rotor {
        part blades : Blade[3];
    }

    part def PitchDrive {
        port pitchCommand : ActuatorPitchInputPort;
    }

    part def Nacelle;

    part def Generator {
        port powerOutput : GeneratorPowerOutputPort;
    }

    part def Anemometer {
        port measurement : AnemometerOutputPort;
    }

    part def PitchController {
        port windInput : ControllerWindInputPort;
        port pitchOutput : ControllerPitchOutputPort;
        port statusOutput : ControllerStatusPort;
        port remoteCommandInput : ControllerCommandInputPort;
    }

    part def Brake;

    part def PowerGrid {
        port powerInput : GridPowerInputPort;
    }

    part def RemoteMonitoringCenter {
        port statusInput : RemoteStatusInputPort;
        port commandOutput : RemoteCommandOutputPort;
    }

    part def WindTurbine {
        doc /* Rated power is expressed in MW; lengths in m; wind speeds in m/s; angles in degrees. */

        attribute ratedPower_MW : Real = 5.0;
        attribute rotorDiameter_m : Real = 126.0;
        attribute ratedWindSpeed_mps : Real = 12.0;
        attribute cutOutWindSpeed_mps : Real = 25.0;
        attribute minimumPitchAngle_deg : Real = 0.0;
        attribute maximumPitchAngle_deg : Real = 90.0;

        part rotor : Rotor;
        part pitchDrive : PitchDrive;
        part nacelle : Nacelle;
        part generator : Generator;
        part anemometer : Anemometer;
        part pitchController : PitchController;
        part brake : Brake;

        part grid : PowerGrid;
        part remoteMonitoringCenter : RemoteMonitoringCenter;

        perform outputAdjustment : AdjustOutput;
        state operation : TurbineOperation;
        calc estimatedAerodynamicPower : CalculateAerodynamicPower;

        interface windMeasurement :
            WindMeasurementInterface connect
                anemometer.measurement to pitchController.windInput;

        interface pitchCommandLink :
            PitchCommandInterface connect
                pitchController.pitchOutput to pitchDrive.pitchCommand;

        interface generatorToGrid :
            GridPowerInterface connect
                generator.powerOutput to grid.powerInput;

        interface statusToRemote :
            RemoteStatusInterface connect
                pitchController.statusOutput to remoteMonitoringCenter.statusInput;

        interface commandFromRemote :
            RemoteCommandInterface connect
                remoteMonitoringCenter.commandOutput to pitchController.remoteCommandInput;
    }
}
