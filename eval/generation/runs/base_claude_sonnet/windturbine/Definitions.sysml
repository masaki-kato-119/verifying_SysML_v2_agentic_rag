package WindTurbineDefinitions {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    // ---- 属性の型 ----
    attribute def PowerMW :> Real;
    attribute def LengthM :> Real;
    attribute def SpeedMS :> Real;
    attribute def AngleDeg :> Real;

    // ---- ポートで流す項目 ----
    item def WindSpeedData {
        attribute speed : SpeedMS;
    }
    item def PitchCommand {
        attribute angle : AngleDeg;
    }
    item def ElectricPower {
        attribute power : PowerMW;
    }
    item def StatusReport {
        attribute state : String;
        attribute outputPower : PowerMW;
        attribute pitchAngle : AngleDeg;
    }
    item def RemoteCommand {
        attribute command : String;
    }

    // ---- ポート定義 ----
    port def WindSpeedOutPort {
        out item windSpeed : WindSpeedData;
    }
    port def PitchCommandOutPort {
        out item pitchCommand : PitchCommand;
    }
    port def PowerOutPort {
        out item electricPower : ElectricPower;
    }
    port def MonitoringPort {
        out item status : StatusReport;
        in item command : RemoteCommand;
    }

    // ---- インタフェース定義 ----
    interface def WindSpeedInterface {
        end port source : WindSpeedOutPort;
        end port target : ~WindSpeedOutPort;
    }
    interface def PitchCommandInterface {
        end port source : PitchCommandOutPort;
        end port target : ~PitchCommandOutPort;
    }
    interface def PowerInterface {
        end port source : PowerOutPort;
        end port target : ~PowerOutPort;
    }
    interface def MonitoringInterface {
        end port controllerSide : MonitoringPort;
        end port centerSide : ~MonitoringPort;
    }

    // ---- 部品定義 ----
    part def Blade {
        attribute length : LengthM;
        attribute pitchAngle : AngleDeg;
    }
    part def Rotor {
        attribute diameter : LengthM;
        part blades : Blade[3];
    }
    part def PitchDrive {
        attribute maxRate : Real;  // deg/s
        port commandIn : ~PitchCommandOutPort;
    }
    part def Generator {
        attribute ratedPower : PowerMW;
        port powerOut : PowerOutPort;
    }
    part def Anemometer {
        port windOut : WindSpeedOutPort;
    }
    part def Brake;
    part def PitchController {
        port windIn : ~WindSpeedOutPort;
        port pitchOut : PitchCommandOutPort;
        port monitoring : MonitoringPort;
    }
    part def Nacelle {
        part generator : Generator;
        part anemometer : Anemometer;
        part brake : Brake;
    }
    part def PowerGrid {
        port powerIn : ~PowerOutPort;
    }
    part def RemoteMonitoringCenter {
        port monitoring : ~MonitoringPort;
    }
    part def WindTurbine {
        attribute ratedPower : PowerMW;
        attribute rotorDiameter : LengthM;
        attribute ratedWindSpeed : SpeedMS;
        attribute cutOutWindSpeed : SpeedMS;
        attribute pitchAngleMin : AngleDeg;
        attribute pitchAngleMax : AngleDeg;
    }

    // ---- 計算: 風車の出力 P = 1/2 * rho * A * v^3 * Cp ----
    calc def WindPower {
        in airDensity : Real;     // kg/m^3
        in sweptArea : Real;      // m^2
        in windSpeed : Real;      // m/s
        in powerCoefficient : Real;
        return power : Real = 0.5 * airDensity * sweptArea * windSpeed ** 3 * powerCoefficient;
    }
}
