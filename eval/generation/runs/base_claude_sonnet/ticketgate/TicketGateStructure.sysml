package TicketGateStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // ---- 値・信号の型 ----
    attribute def CardInfo {
        attribute cardId : String;
        attribute valid : Boolean;
    }

    enum def DoorCommand {
        enum open;
        enum close;
    }

    // ---- ポート定義 ----
    port def CardInfoPort {
        out attribute cardInfo : CardInfo;
    }

    port def FareQueryPort {
        out attribute queryCardId : String;
        in attribute fare : Real;
        in attribute balance : Real;
    }

    port def DoorCommandPort {
        out attribute command : DoorCommand;
    }

    // ---- インタフェース定義 ----
    interface def CardInfoInterface {
        end reader : CardInfoPort;
        end controller : ~CardInfoPort;
    }

    interface def FareQueryInterface {
        end controller : FareQueryPort;
        end server : ~FareQueryPort;
    }

    interface def DoorCommandInterface {
        end controller : DoorCommandPort;
        end door : ~DoorCommandPort;
    }

    // ---- 部品定義 ----
    part def Passenger;

    part def StationServer {
        port queryPort : ~FareQueryPort;
    }

    part def CardReader {
        port cardOut : CardInfoPort;
    }

    part def Controller {
        port cardIn : ~CardInfoPort;
        port queryPort : FareQueryPort;
        port doorCmdOut : DoorCommandPort;
    }

    part def Door {
        port doorCmdIn : ~DoorCommandPort;
    }

    part def PassageSensor;

    part def Display;

    part def TicketGate {
        attribute passageTime : TimeValue = 1 [s];
        attribute doorCloseSpeed : TimeValue = 0.5 [s];
        attribute decisionTime : TimeValue = 0.15 [s];

        part cardReader : CardReader;
        part controller : Controller;
        part door : Door;
        part passageSensor : PassageSensor;
        part display : Display;

        interface cardLink : CardInfoInterface
            connect reader ::> cardReader.cardOut to controller ::> controller.cardIn;
        interface doorLink : DoorCommandInterface
            connect controller ::> controller.doorCmdOut to door ::> door.doorCmdIn;
    }

    // ---- 外部を含む全体 ----
    part def TicketGateSystem {
        part passenger : Passenger;
        part ticketGate : TicketGate;
        part stationServer : StationServer;

        interface fareLink : FareQueryInterface
            connect controller ::> ticketGate.controller.queryPort to server ::> stationServer.queryPort;
    }
}
