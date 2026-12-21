package EBikeConfiguration {
    import ScalarValues::*;
    import EBikeDefinitions::*;
    import EBikeBehavior::*;

    part ebikeSystem {
        part rider : Rider {
            attribute :>> massKg = 75.0;
        }
        part charger : Charger;

        part ebike : EBike {
            attribute :>> massKg = 22.0;
            attribute :>> ratedPowerW = 250.0;
            attribute :>> batteryCapacityWh = 500.0;
            attribute :>> ratedVoltageV = 36.0;
            attribute :>> maxAssistSpeedKmh = 24.0;
            attribute :>> consumptionWhPerKm = 7.0;

            part frame : Frame {
                attribute :>> massKg = 8.0;
            }
            part motor : Motor {
                attribute :>> massKg = 3.5;
                attribute :>> ratedPowerW = 250.0;
            }
            part battery : Battery {
                attribute :>> massKg = 3.0;
                attribute :>> capacityWh = 500.0;
                attribute :>> ratedVoltageV = 36.0;
            }
            part controller : Controller {
                attribute :>> massKg = 0.5;
                attribute :>> maxAssistSpeedKmh = 24.0;

                perform assistRide : AssistRide;
            }
            part torqueSensor : TorqueSensor {
                attribute :>> massKg = 0.3;
            }
            part speedSensor : SpeedSensor {
                attribute :>> massKg = 0.1;
            }
            part display : Display {
                attribute :>> massKg = 0.2;
            }

            // センサー → コントローラ
            interface torqueLink : TorqueInterface connect
                torqueSensor.torqueOut to controller.torqueIn;
            interface speedLink : SpeedInterface connect
                speedSensor.speedOut to controller.speedIn;
            // コントローラ → モーター
            interface motorLink : MotorCommandInterface connect
                controller.motorOut to motor.commandIn;
            // 表示器 ⇔ コントローラ
            interface displayLinkConn : DisplayInterface connect
                controller.displayLink to display.displayLink;
        }

        // 充電器 → バッテリー
        interface chargeLink : ChargeInterface connect
            charger.chargeOut to ebike.battery.chargeIn;

        // 航続距離の計算
        calc estimatedRange : EstimateRange {
            in capacityWh = ebike.batteryCapacityWh;
            in consumptionWhPerKm = ebike.consumptionWhPerKm;
        }
    }
}
