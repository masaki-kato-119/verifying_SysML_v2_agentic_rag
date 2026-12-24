package CoffeeDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def Water;
    item def HotWater;
    item def CoffeeBeans;
    item def GroundCoffee;
    item def Coffee;
    item def ElectricPower;
    item def DriveCommand;
    item def DisplayInfo;
    item def UserOperation;

    item def BrewRequest;
    item def BrewComplete;
    item def CleanRequest;
    item def CleanComplete;
    item def ResetRequest;

    port def WaterPort {
        out item water : Water;
    }
    port def PanelLinkPort {
        out item command : BrewRequest;
        in item display : DisplayInfo;
    }
    port def DrivePort {
        out item drive : DriveCommand;
    }
    port def PowerPort {
        out item power : ElectricPower;
    }
    port def UserPort {
        out item operation : UserOperation;
        in item indication : DisplayInfo;
    }

    interface def WaterSupplyInterface {
        end source : WaterPort;
        end sink : ~WaterPort;
        flow source.water to sink.water;
    }
    interface def PanelInterface {
        end panelSide : PanelLinkPort;
        end boardSide : ~PanelLinkPort;
        flow panelSide.command to boardSide.command;
        flow boardSide.display to panelSide.display;
    }
    interface def DriveInterface {
        end source : DrivePort;
        end sink : ~DrivePort;
        flow source.drive to sink.drive;
    }
    interface def PowerInterface {
        end source : PowerPort;
        end sink : ~PowerPort;
        flow source.power to sink.power;
    }
    interface def UserInterface {
        end userSide : UserPort;
        end machineSide : ~UserPort;
        flow userSide.operation to machineSide.operation;
        flow machineSide.indication to userSide.indication;
    }

    calc def PreheatTime {
        doc /* 予熱時間 = 水の密度 × 水量 × 比熱 × 温度上昇 / ヒーター出力（損失は無視） */
        in waterVolume : VolumeValue;
        in temperatureRise : TemperatureDifferenceValue;
        in heaterPower : PowerValue;
        attribute waterDensity : MassDensityValue = 1000 [kg/m^3];
        attribute specificHeat : SpecificHeatCapacityValue = 4186 [J/(kg*K)];
        return : DurationValue = waterDensity * waterVolume * specificHeat * temperatureRise / heaterPower;
    }
}
