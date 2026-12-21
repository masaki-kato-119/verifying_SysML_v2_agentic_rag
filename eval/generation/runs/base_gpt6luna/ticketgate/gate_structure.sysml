package GateStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def CardInfo;
    item def FareBalanceQuery;
    item def FareBalanceReply;
    item def DoorCommand;

    port def ReaderCardOutputPort {
        out item cardInfo : CardInfo;
    }

    port def ControllerCardInputPort {
        in item cardInfo : CardInfo;
    }

    port def ControllerServerPort {
        out item query : FareBalanceQuery;
        in item reply : FareBalanceReply;
    }

    port def ServerControllerPort {
        in item query : FareBalanceQuery;
        out item reply : FareBalanceReply;
    }

    port def ControllerDoorPort {
        out item command : DoorCommand;
    }

    port def DoorCommandInputPort {
        in item command : DoorCommand;
    }

    interface def ReaderToControllerInterface {
        end reader : ReaderCardOutputPort;
        end controller : ControllerCardInputPort;
    }

    interface def ControllerToServerInterface {
        end controller : ControllerServerPort;
        end server : ServerControllerPort;
    }

    interface def ControllerToDoorInterface {
        end controller : ControllerDoorPort;
        end door : DoorCommandInputPort;
    }

    part def ICCardReader {
        port cardOutput : ReaderCardOutputPort;
    }

    part def TurnstileController {
        port cardInput : ControllerCardInputPort;
        port serverPort : ControllerServerPort;
        port doorPort : ControllerDoorPort;
    }

    part def GateDoor {
        port commandInput : DoorCommandInputPort;
    }

    part def PassageSensor;
    part def Display;
    part def Passenger;
    part def StationServer {
        port controllerPort : ServerControllerPort;
    }

    part def Turnstile {
        part reader : ICCardReader;
        part controller : TurnstileController;
        part door : GateDoor;
        part passageSensor : PassageSensor;
        part display : Display;

        attribute passageTime : Real = 1.0 [s];
        attribute doorClosingSpeed : Real = 1.0 [s];
        attribute cardDecisionTime : Real = 0.15 [s];
        attribute peoplePerMinute : Real = 60.0;
    }

    part def StationGateSystem {
        part turnstile : Turnstile;
        part passenger : Passenger;
        part stationServer : StationServer;

        interface readerToController : ReaderToControllerInterface
            connect turnstile.reader.cardOutput to turnstile.controller.cardInput;

        interface controllerToServer : ControllerToServerInterface
            connect turnstile.controller.serverPort to stationServer.controllerPort;

        interface controllerToDoor : ControllerToDoorInterface
            connect turnstile.controller.doorPort to turnstile.door.commandInput;
    }
}
