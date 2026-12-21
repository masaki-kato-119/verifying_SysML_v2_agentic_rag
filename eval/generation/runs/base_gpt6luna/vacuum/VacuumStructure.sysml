package VacuumStructure {
    private import ScalarValues::*;
    private import VacuumDefinitions::*;
    private import VacuumBehavior::*;

    part def VacuumBody {
        attribute mass_kg : Real;
    }

    part def DriveWheelModule {
        attribute maximumSpeed_mps : Real;
        port driveCommandIn : ActuatorCommandInputPort;
        perform action driveAlongRoute : DriveAlongRoute;
    }

    part def SuctionFan {
        attribute suctionForce_Pa : Real;
        port driveCommandIn : ActuatorCommandInputPort;
        perform action generateSuction : GenerateSuction;
    }

    part def MainBrush {
        port driveCommandIn : ActuatorCommandInputPort;
        perform action brushFloor : BrushFloor;
    }

    part def DustBox {
        attribute capacity_L : Real;
    }

    part def Battery {
        attribute capacity_mAh : Real;
        port chargeIn : BatteryPowerInputPort;
    }

    part def LiDARSensor {
        port measurementOut : MeasurementOutputPort;
        perform action buildMap : BuildMap;
    }

    part def StepSensor {
        attribute detectionHeight_mm : Real;
        attribute stopOnDetection : Boolean;
        port measurementOut : MeasurementOutputPort;
    }

    part def ControlBoard {
        port lidarMeasurementIn : MeasurementInputPort;
        port stepMeasurementIn : MeasurementInputPort;
        port driveCommandOut : ActuatorCommandOutputPort;
        port fanCommandOut : ActuatorCommandOutputPort;
        port brushCommandOut : ActuatorCommandOutputPort;
        port appCommandIn : AppCommandInputPort;
        port appStatusOut : AppStatusOutputPort;

        perform action planRoute : PlanRoute;
        perform action returnToDock : ReturnToDock;
    }

    state def VacuumLifecycle {
        attribute batteryLow : Boolean;
        attribute dockArrived : Boolean;
        attribute brushJammed : Boolean;

        state Idle;
        state Cleaning;
        state Returning;
        state Charging;
        state Error;

        transition first Idle then Cleaning;
        transition lowBattery first Cleaning then Returning if batteryLow == true;
        transition dockReached first Returning then Charging if dockArrived == true;
        transition brushJam first Cleaning then Error if brushJammed == true;
        transition chargeComplete first Charging then Idle;
        transition errorCleared first Error then Idle;
    }

    part def RobotVacuum {
        attribute mass_kg : Real;
        attribute suctionForce_Pa : Real;
        attribute batteryCapacity_mAh : Real;
        attribute averageCurrent_mA : Real;
        attribute maximumSpeed_mps : Real;
        attribute dustBoxCapacity_L : Real;

        part body : VacuumBody;
        part driveWheels : DriveWheelModule;
        part fan : SuctionFan;
        part mainBrush : MainBrush;
        part dustBox : DustBox;
        part battery : Battery;
        part lidar : LiDARSensor;
        part stepSensor : StepSensor;
        part controller : ControlBoard;

        state lifecycle : VacuumLifecycle;

        interface lidarData : SensorDataInterface
            connect lidar.measurementOut to controller.lidarMeasurementIn;
        interface stepData : SensorDataInterface
            connect stepSensor.measurementOut to controller.stepMeasurementIn;
        interface driveCommands : ActuatorCommandInterface
            connect controller.driveCommandOut to driveWheels.driveCommandIn;
        interface fanCommands : ActuatorCommandInterface
            connect controller.fanCommandOut to fan.driveCommandIn;
        interface brushCommands : ActuatorCommandInterface
            connect controller.brushCommandOut to mainBrush.driveCommandIn;

        perform action cleanRoom : CleanRoom;
    }

    part def User {
    }

    part def ChargingDock {
        port powerOut : DockPowerOutputPort;
    }

    part def SmartphoneApp {
        port commandOut : AppCommandOutputPort;
        port statusIn : AppStatusInputPort;
    }

    part def HomeCleaningSystem {
        part vacuum : RobotVacuum;
        part user : User;
        part chargingDock : ChargingDock;
        part smartphoneApp : SmartphoneApp;

        interface appCommands : AppCommandInterface
            connect smartphoneApp.commandOut to vacuum.controller.appCommandIn;
        interface appStatus : AppStatusInterface
            connect vacuum.controller.appStatusOut to smartphoneApp.statusIn;
        interface dockPower : DockPowerInterface
            connect chargingDock.powerOut to vacuum.battery.chargeIn;
    }
}
