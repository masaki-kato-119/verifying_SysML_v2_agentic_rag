package VacuumStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import VacuumDefinitions::*;
    import VacuumBehavior::*;
    import VacuumStates::*;

    part vacuumSystem {
        part user : User;
        part dock : ChargingDock;
        part app : SmartphoneApp;

        part vacuum : RobotVacuum {
            attribute :>> totalMass : MassValue = 3.5 [kg];
            attribute :>> suctionPower : PressureValue = 2500 [Pa];
            attribute :>> batteryCapacityMah : CapacityMah = 5200;
            attribute :>> travelSpeed : SpeedValue = 0.3 [m/s];
            attribute :>> dustBoxCapacity : VolumeLiter = 0.6;
            attribute averageCurrentMa : ScalarValues::Real = 3000;

            part body : VacuumBody {
                attribute :>> mass = 1.2 [kg];
            }
            part wheels : DriveWheelModule {
                attribute :>> mass = 0.6 [kg];
                attribute :>> maxSpeed = 0.3 [m/s];
            }
            part fan : SuctionFan {
                attribute :>> mass = 0.4 [kg];
                attribute :>> suction = 2500 [Pa];
            }
            part brush : MainBrush {
                attribute :>> mass = 0.2 [kg];
            }
            part dustBox : DustBox {
                attribute :>> mass = 0.3 [kg];
                attribute :>> capacity = 0.6;
            }
            part battery : Battery {
                attribute :>> mass = 0.5 [kg];
                attribute :>> capacityMah = 5200;
            }
            part lidar : LidarSensor {
                attribute :>> mass = 0.15 [kg];
            }
            part cliffSensor : CliffSensor {
                attribute :>> mass = 0.05 [kg];
            }
            part controller : ControlBoard {
                attribute :>> mass = 0.1 [kg];
            }

            // internal connections through interfaces
            interface lidarLink : MeasurementInterface connect source ::> lidar.measureOut to sink ::> controller.lidarIn;
            interface cliffLink : MeasurementInterface connect source ::> cliffSensor.measureOut to sink ::> controller.cliffIn;
            interface driveLink : DriveInterface connect source ::> controller.driveOut to sink ::> wheels.driveIn;
            interface fanLink : FanInterface connect source ::> controller.fanOut to sink ::> fan.fanIn;

            // function allocation (perform)
            perform action cleanRoom : CleanRoom;
            perform cleanRoom.buildMap;
            perform cleanRoom.planRoute;
            perform cleanRoom.cleanWhileDriving;
            perform cleanRoom.returnToDock;

            // state machine
            exhibit state vacuumStates : VacuumStateMachine;
        }

        interface dockLink : PowerSupplyInterface connect source ::> dock.powerOut to sink ::> vacuum.battery.chargeIn;
        interface appLink : AppInterface connect vacuumSide ::> vacuum.controller.appPort to appSide ::> app.appPort;
    }
}
