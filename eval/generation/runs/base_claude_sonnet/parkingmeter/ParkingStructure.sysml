package ParkingStructure {
    import ScalarValues::*;

    item def UnlockCommand {
        attribute spaceNumber : Integer;
    }

    item def SalesData {
        attribute amount : Integer;
    }

    port def UnlockCommandOut {
        out item unlockCommand : UnlockCommand;
    }

    port def UnlockCommandIn {
        in item unlockCommand : UnlockCommand;
    }

    port def SalesOut {
        out item sales : SalesData;
    }

    port def SalesIn {
        in item sales : SalesData;
    }

    interface def UnlockInterface {
        end port source : UnlockCommandOut;
        end port target : UnlockCommandIn;
    }

    interface def SalesInterface {
        end port source : SalesOut;
        end port target : SalesIn;
    }

    part def Controller;
    part def CoinSlot;
    part def BillSlot;
    part def Display;
    part def ReceiptPrinter;

    part def FareMachine {
        attribute ratePer30Min : Integer;
        attribute maxFee : Integer;

        part controller : Controller;
        part coinSlot : CoinSlot;
        part billSlot : BillSlot;
        part display : Display;
        part receiptPrinter : ReceiptPrinter;

        port unlockOut : UnlockCommandOut;
        port salesOut : SalesOut;
    }

    part def User;

    part def LockPlate {
        port unlockIn : UnlockCommandIn;
    }

    part def ManagementServer {
        port salesIn : SalesIn;
    }

    part def ParkingSystem {
        part fareMachine : FareMachine;
        part user : User;
        part lockPlate : LockPlate;
        part managementServer : ManagementServer;

        interface unlockLink : UnlockInterface connect
            source ::> fareMachine.unlockOut to target ::> lockPlate.unlockIn;

        interface salesLink : SalesInterface connect
            source ::> fareMachine.salesOut to target ::> managementServer.salesIn;
    }
}
