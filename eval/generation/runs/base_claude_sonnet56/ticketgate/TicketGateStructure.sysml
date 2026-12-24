package TicketGateStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def CardData {
        attribute cardId : String;
        attribute balance : Integer;
    }
    item def FareQuery {
        attribute cardId : String;
    }
    item def FareReply {
        attribute fare : Integer;
        attribute balance : Integer;
        attribute isValid : Boolean;
    }
    item def DoorCommand {
        attribute isOpenRequest : Boolean;
    }
    item def PassageSignal {
        attribute personDetected : Boolean;
    }
    item def DisplayMessage {
        attribute text : String;
    }

    port def CardDataPort {
        out item cardData : CardData;
    }
    port def FareQueryPort {
        out item query : FareQuery;
        in item reply : FareReply;
    }
    port def DoorCommandPort {
        out item command : DoorCommand;
    }
    port def PassagePort {
        out item passage : PassageSignal;
    }
    port def DisplayPort {
        out item message : DisplayMessage;
    }

    interface def CardDataInterface {
        end port source : CardDataPort;
        end port target : ~CardDataPort;
        flow of CardData from source.cardData to target.cardData;
    }
    interface def FareQueryInterface {
        end port client : FareQueryPort;
        end port server : ~FareQueryPort;
        flow of FareQuery from client.query to server.query;
        flow of FareReply from server.reply to client.reply;
    }
    interface def DoorCommandInterface {
        end port source : DoorCommandPort;
        end port target : ~DoorCommandPort;
        flow of DoorCommand from source.command to target.command;
    }
    interface def PassageInterface {
        end port source : PassagePort;
        end port target : ~PassagePort;
        flow of PassageSignal from source.passage to target.passage;
    }
    interface def DisplayInterface {
        end port source : DisplayPort;
        end port target : ~DisplayPort;
        flow of DisplayMessage from source.message to target.message;
    }

    part def IcCardReader {
        port cardOut : CardDataPort;
    }
    part def Controller {
        port cardIn : ~CardDataPort;
        port farePort : FareQueryPort;
        port doorOut : DoorCommandPort;
        port passageIn : ~PassagePort;
        port displayOut : DisplayPort;
    }
    part def Door {
        attribute closingTime : DurationValue;
        port commandIn : ~DoorCommandPort;
    }
    part def PassageSensor {
        port passageOut : PassagePort;
    }
    part def Display {
        port messageIn : ~DisplayPort;
    }

    part def TicketGate {
        attribute passageTime : DurationValue;
        attribute judgementTime : DurationValue;

        part reader : IcCardReader;
        part controller : Controller;
        part door : Door;
        part sensor : PassageSensor;
        part display : Display;

        interface cardLink : CardDataInterface connect reader.cardOut to controller.cardIn;
        interface doorLink : DoorCommandInterface connect controller.doorOut to door.commandIn;
        interface passageLink : PassageInterface connect sensor.passageOut to controller.passageIn;
        interface displayLink : DisplayInterface connect controller.displayOut to display.messageIn;
    }

    part def Passenger;
    part def StationServer {
        port farePort : ~FareQueryPort;
    }

    part def StationContext {
        part gate : TicketGate;
        part passenger : Passenger;
        part server : StationServer;

        interface fareLink : FareQueryInterface connect gate.controller.farePort to server.farePort;
    }
}
