package Definitions {
    import ScalarValues::*;

    // ---- 量の型（単位は名前で表す） ----
    attribute def PowerKW :> Real;
    attribute def VoltageV :> Real;
    attribute def CurrentA :> Real;
    attribute def PercentValue :> Real;
    attribute def LengthM :> Real;
    attribute def EnergyKWh :> Real;
    attribute def TimeHours :> Real;

    attribute def VoltageRange {
        attribute minV : VoltageV;
        attribute maxV : VoltageV;
    }

    // ---- 流れるもの ----
    item def ElectricPower;
    item def DCPower :> ElectricPower;
    item def ChargeRequest {
        attribute requestedCurrentA : CurrentA;
        attribute batterySocPercent : PercentValue;
    }
    item def ChargeLimit {
        attribute allowedCurrentA : CurrentA;
    }
    item def AuthRequest {
        attribute userId : String;
    }
    item def AuthResult {
        attribute authorized : Boolean;
    }
    item def BillingRecord {
        attribute energyKWh : EnergyKWh;
        attribute amount : Real;
    }
    item def SessionToken;

    // ---- シグナル（状態遷移用） ----
    item def AuthSucceeded;
    item def VehicleConnected;
    item def InsulationOk;
    item def InsulationFault;
    item def TargetSocReached;
    item def FaultCleared;
    item def SessionAborted;

    // ---- ポート定義 ----
    port def GridPowerPort {
        in item power : ElectricPower;
    }
    port def DCSupplyPort {
        out item power : DCPower;
    }
    port def ChargeCommPort {
        out item request : ChargeRequest;
        in item limit : ChargeLimit;
    }
    port def BillingPort {
        out item authRequest : AuthRequest;
        in item authResult : AuthResult;
    }

    // ---- インタフェース定義 ----
    interface def GridPowerInterface {
        end gridEnd : ~GridPowerPort;
        end converterEnd : GridPowerPort;
    }
    interface def DCSupplyInterface {
        end converterEnd : DCSupplyPort;
        end vehicleEnd : ~DCSupplyPort;
    }
    interface def ChargeCommInterface {
        end vehicleEnd : ChargeCommPort;
        end controllerEnd : ~ChargeCommPort;
    }
    interface def BillingInterface {
        end terminalEnd : BillingPort;
        end serverEnd : ~BillingPort;
    }

    // ---- 部品定義 ----
    part def ChargeController {
        port comm : ~ChargeCommPort;
    }
    part def PowerConverter {
        attribute maxOutputPowerKW : PowerKW;
        attribute outputVoltageRange : VoltageRange;
        attribute maxCurrentA : CurrentA;
        attribute efficiencyPercent : PercentValue;
        port gridIn : GridPowerPort;
        port dcOut : DCSupplyPort;
    }
    part def Connector;
    part def ChargeCable {
        attribute lengthM : LengthM;
        part connector : Connector;
    }
    part def CoolingUnit;
    part def InsulationMonitor;
    part def PaymentTerminal {
        port billing : BillingPort;
    }
    part def Display;

    part def ChargingStation {
        attribute maxOutputPowerKW : PowerKW;
        attribute outputVoltageRange : VoltageRange;
        attribute maxCurrentA : CurrentA;
        attribute efficiencyPercent : PercentValue;
        attribute cableLengthM : LengthM;

        part controller : ChargeController;
        part converter : PowerConverter;
        part cable : ChargeCable;
        part cooling : CoolingUnit;
        part insulationMonitor : InsulationMonitor;
        part paymentTerminal : PaymentTerminal;
        part display : Display;
    }

    // ---- 外部 ----
    part def ElectricVehicle {
        attribute batteryCapacityKWh : EnergyKWh;
        port dcIn : ~DCSupplyPort;
        port comm : ChargeCommPort;
    }
    part def PowerGrid {
        port feed : ~GridPowerPort;
    }
    part def User;
    part def BillingServer {
        port billing : ~BillingPort;
    }
}
