package SortingStructure {
    private import ScalarValues::*;

    item def BarcodeData {
        attribute code : String;
    }

    item def DestinationCode {
        attribute code : String;
    }

    item def SwitchCommand {
        attribute gateIndex : Integer;
        attribute position : String;
    }

    item def Parcel {
        attribute identifier : String;
    }

    port def BarcodeOutputPort {
        out item reading : BarcodeData;
    }

    port def BarcodeInputPort {
        in item reading : BarcodeData;
    }

    port def GateCommandOutputPort {
        out item command : SwitchCommand;
    }

    port def GateCommandInputPort {
        in item command : SwitchCommand;
    }

    port def ControllerWMSPort {
        out item destinationQuery : BarcodeData;
        in item destinationReply : DestinationCode;
    }

    port def WMSControllerPort {
        in item destinationQuery : BarcodeData;
        out item destinationReply : DestinationCode;
    }

    interface def BarcodeReadInterface {
        end port source : BarcodeOutputPort;
        end port target : BarcodeInputPort;
        flow of BarcodeData from source.reading to target.reading;
    }

    interface def GateCommandInterface {
        end port source : GateCommandOutputPort;
        end port target : GateCommandInputPort;
        flow of SwitchCommand from source.command to target.command;
    }

    interface def WMSQueryInterface {
        end port controller : ControllerWMSPort;
        end port warehouse : WMSControllerPort;
        flow of BarcodeData from controller.destinationQuery to warehouse.destinationQuery;
        flow of DestinationCode from warehouse.destinationReply to controller.destinationReply;
    }

    part def Conveyor {
        attribute beltSpeed_m_per_s : Real;
    }

    part def DriveMotor;

    part def BarcodeReader {
        port readOut : BarcodeOutputPort;
    }

    part def SortingGate {
        port commandIn : GateCommandInputPort;
    }

    part def Controller {
        port barcodeIn : BarcodeInputPort;
        port gate1Out : GateCommandOutputPort;
        port gate2Out : GateCommandOutputPort;
        port wmsPort : ControllerWMSPort;
    }

    part def WarehouseManagementSystem {
        port controllerPort : WMSControllerPort;
    }

    part def SortingLine {
        part conveyor : Conveyor;
        part motor : DriveMotor;
        part barcodeReader : BarcodeReader;
        part gate1 : SortingGate;
        part gate2 : SortingGate;
        part controller : Controller;
        part warehouse : WarehouseManagementSystem;

        attribute capacity_items_per_hour : Real;

        interface barcodeRead : BarcodeReadInterface
            connect barcodeReader.readOut to controller.barcodeIn;

        interface gate1Command : GateCommandInterface
            connect controller.gate1Out to gate1.commandIn;

        interface gate2Command : GateCommandInterface
            connect controller.gate2Out to gate2.commandIn;

        interface warehouseQuery : WMSQueryInterface
            connect controller.wmsPort to warehouse.controllerPort;
    }
}
