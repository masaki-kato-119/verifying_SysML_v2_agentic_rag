package ParkingPaymentStructure {
    private import ScalarValues::*;

    item def UnlockCommand {
        attribute spaceNumber : Integer;
    }

    item def SalesRecord {
        attribute amountYen : Real;
    }

    item def Receipt {
        attribute amountYen : Real;
    }

    port def UnlockCommandPort {
        out item unlockCommand : UnlockCommand;
    }

    port def LockPlateCommandPort {
        in item unlockCommand : UnlockCommand;
    }

    port def SalesTransmitPort {
        out item salesRecord : SalesRecord;
    }

    port def SalesReceivePort {
        in item salesRecord : SalesRecord;
    }

    interface def BarrierUnlockInterface {
        end port machineEnd : UnlockCommandPort;
        end port lockPlateEnd : LockPlateCommandPort;
    }

    interface def SalesReportingInterface {
        end port machineEnd : SalesTransmitPort;
        end port serverEnd : SalesReceivePort;
    }

    part def Controller;
    part def CoinInput;
    part def BanknoteInput;
    part def Display;
    part def ReceiptPrinter;

    part def ParkingUser;

    part def LockPlate {
        port commandPort : LockPlateCommandPort;
    }

    part def ManagementServer {
        port salesPort : SalesReceivePort;
    }

    part def PaymentMachine {
        part controller : Controller;
        part coinInput : CoinInput;
        part banknoteInput : BanknoteInput;
        part display : Display;
        part receiptPrinter : ReceiptPrinter;

        port unlockCommandPort : UnlockCommandPort;
        port salesTransmitPort : SalesTransmitPort;

        attribute rateYenPer30Min : Real;
        attribute maxFeeYen : Real;
    }

    part def ParkingPaymentSystem {
        part paymentMachine : PaymentMachine;
        part user : ParkingUser;
        part lockPlate : LockPlate;
        part managementServer : ManagementServer;

        interface unlockConnection : BarrierUnlockInterface
            connect paymentMachine.unlockCommandPort to lockPlate.commandPort;

        interface salesConnection : SalesReportingInterface
            connect paymentMachine.salesTransmitPort to managementServer.salesPort;
    }
}
