package CrossingStructure {
    public import ScalarValues::*;
    public import CrossingDefinitions::*;
    public import CrossingBehavior::*;

    part def CrossingController {
        port approachDetection : ~DetectionPort;
        port passageDetection : ~DetectionPort;
        port obstacleDetection : ~DetectionPort;
        port barrierCommand : CommandPort;
        port warningLightCommand : CommandPort;
        port warningSoundCommand : CommandPort;
        port statusOut : StatusPort;
    }

    part def TrainDetector {
        attribute detectionDistance : Real = 500 [m];
        port signalOut : DetectionPort;
    }

    part def Barrier {
        attribute boomLength : Real = 8 [m];
        port commandIn : ~CommandPort;
    }

    part def WarningLight {
        port commandIn : ~CommandPort;
    }

    part def WarningSoundGenerator {
        attribute soundLevel : Real = 75 [dB];
        port commandIn : ~CommandPort;
    }

    part def ObstacleDetector {
        attribute detectionDistance : Real = 5 [m];
        port signalOut : DetectionPort;
    }

    part def Battery {
        attribute capacity : Real = 40 [Ah];
    }

    part def Train;
    part def RoadUser;

    part def OperationsCenter {
        port statusIn : ~StatusPort;
    }

    part def CrossingSystem {
        attribute warningToBarrierCompletion : Real = 12 [s];
        attribute guaranteedArrivalLeadTime : Real = 35 [s];
        attribute maximumTrainSpeed : Real = 40 [m/s];
        attribute requiredDetectionDistance : Real =
            maximumTrainSpeed * warningToBarrierCompletion;

        part controller : CrossingController;
        part approachDetector : TrainDetector;
        part passageDetector : TrainDetector;
        part barrier : Barrier;
        part warningLight : WarningLight;
        part warningSound : WarningSoundGenerator;
        part obstacleDetector : ObstacleDetector;
        part battery : Battery;

        part train : Train;
        part roadUsers : RoadUser;
        part operationsCenter : OperationsCenter;

        perform closeCrossing : CloseCrossing;
        state crossingLifecycle : CrossingStateMachine;

        interface approachSignal : DetectionInterface
            connect approachDetector.signalOut to controller.approachDetection;

        interface passageSignal : DetectionInterface
            connect passageDetector.signalOut to controller.passageDetection;

        interface obstacleSignal : DetectionInterface
            connect obstacleDetector.signalOut to controller.obstacleDetection;

        interface barrierDrive : CommandInterface
            connect controller.barrierCommand to barrier.commandIn;

        interface lightDrive : CommandInterface
            connect controller.warningLightCommand to warningLight.commandIn;

        interface soundDrive : CommandInterface
            connect controller.warningSoundCommand to warningSound.commandIn;

        interface operationsStatus : StatusInterface
            connect controller.statusOut to operationsCenter.statusIn;
    }
}
