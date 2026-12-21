package AgvStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import AgvDefs::*;
    import AgvBehavior::*;

    calc def OperatingTime {
        in capacity : EnergyValue;
        in avgPower : PowerValue;
        return time : DurationValue = capacity / avgPower;
    }

    part def Agv {
        attribute maxPayload : MassValue = 100 [kg];
        attribute maxSpeed : SpeedValue = 1.5 [m / s];
        attribute avgPower : PowerValue = 400 [W];

        part body : Body {
            attribute :>> mass = 90 [kg];
        }
        part driveLeft : DriveModule {
            attribute :>> mass = 15 [kg];
        }
        part driveRight : DriveModule {
            attribute :>> mass = 15 [kg];
        }
        part battery : Battery {
            attribute :>> mass = 40 [kg];
            attribute :>> capacity = 18000000.0 [J];
            attribute :>> ratedVoltage = 48 [V];
        }
        part nav : NavigationController {
            attribute :>> mass = 5 [kg];
        }
        part lidar : Lidar {
            attribute :>> mass = 3 [kg];
        }
        part scanner : SafetyScanner {
            attribute :>> mass = 2 [kg];
        }

        // 総質量のロールアップ
        attribute totalMass : MassValue =
            body.mass + driveLeft.mass + driveRight.mass + battery.mass
            + nav.mass + lidar.mass + scanner.mass;

        // 走行可能時間（バッテリー容量 / 平均消費電力）
        attribute runtime : DurationValue = OperatingTime(battery.capacity, avgPower);

        // 振る舞いの割り当て
        action transport : TransportTask;
        perform transport.receiveCommand;
        part navPerform : NavigationController :> nav {
            perform transport.planRoute;
        }
        part drivePerform : DriveModule :> driveLeft {
            perform transport.drive;
        }
    }

    part def AgvSystem {
        part agv : Agv;
        part server : ControlServer;
        part station : ChargingStation;

        interface wireless : WirelessLink connect server.link to agv.nav.link;
        interface charging : ChargeLink connect station.chargeOut to agv.battery.chargeIn;
        interface scanning : ScanLink connect agv.lidar.scanOut to agv.nav.scanIn;
        interface speedLeft : SpeedLink connect agv.nav.speedOut to agv.driveLeft.speedIn;
        interface speedRight : SpeedLink connect agv.nav.speedOut to agv.driveRight.speedIn;
    }

    part agvSystem : AgvSystem;
}
