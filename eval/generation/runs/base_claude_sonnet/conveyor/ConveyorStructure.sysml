package ConveyorStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- ポート定義 ----
    port def ScanResultPort {
        out item barcode : String;
    }
    port def ScanResultInPort {
        in item barcode : String;
    }
    port def SwitchCommandOutPort {
        out item gateCommand : String;
    }
    port def SwitchCommandInPort {
        in item gateCommand : String;
    }
    port def DestinationQueryPort {
        out item queryBarcode : String;
        in item destination : String;
    }
    port def DestinationServicePort {
        in item queryBarcode : String;
        out item destination : String;
    }

    // ---- インタフェース定義 ----
    interface def ScanResultInterface {
        end source : ScanResultPort;
        end target : ScanResultInPort;
    }
    interface def SwitchCommandInterface {
        end source : SwitchCommandOutPort;
        end target : SwitchCommandInPort;
    }
    interface def DestinationQueryInterface {
        end requester : DestinationQueryPort;
        end provider : DestinationServicePort;
    }

    // ---- 部品定義 ----
    part def BeltConveyor {
        attribute beltSpeed : SpeedValue;
    }
    part def DriveMotor;
    part def BarcodeReader {
        port scanOut : ScanResultPort;
    }
    part def SortingGate {
        port commandIn : SwitchCommandInPort;
    }
    part def Controller {
        port scanIn : ScanResultInPort;
        port gate1Cmd : SwitchCommandOutPort;
        port gate2Cmd : SwitchCommandOutPort;
        port wmsQuery : DestinationQueryPort;
    }
    part def WarehouseManagementSystem {
        port queryService : DestinationServicePort;
    }

    // ---- 仕分けライン ----
    part def SortingLine {
        attribute throughput : Real;   // 処理能力 [個/時]

        part conveyor : BeltConveyor;
        part motor : DriveMotor;
        part reader : BarcodeReader;
        part gate1 : SortingGate;
        part gate2 : SortingGate;
        part controller : Controller;

        interface scanLink : ScanResultInterface connect source ::> reader.scanOut to target ::> controller.scanIn;
        interface gate1Link : SwitchCommandInterface connect source ::> controller.gate1Cmd to target ::> gate1.commandIn;
        interface gate2Link : SwitchCommandInterface connect source ::> controller.gate2Cmd to target ::> gate2.commandIn;
    }

    // ---- 全体システム ----
    part def SortingSystem {
        part line : SortingLine;
        part wms : WarehouseManagementSystem;

        interface wmsLink : DestinationQueryInterface connect requester ::> line.controller.wmsQuery to provider ::> wms.queryService;
    }

    part sortingSystem : SortingSystem;
}
