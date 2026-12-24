package GateStructure {
    private import ISQ::*;
    private import SI::*;
    private import GateBehaviorRequirements::GateDoorStates;

    item def CardData;
    item def CardInfo;
    item def FareInquiry;
    item def FareResponse;
    item def DoorCommand;
    item def PassageSignal;
    item def DisplayText;

    port def CardPort {
        out item card : CardData;
    }
    port def CardInfoPort {
        out item info : CardInfo;
    }
    port def FarePort {
        out item inquiry : FareInquiry;
        in item response : FareResponse;
    }
    port def DoorCommandPort {
        out item command : DoorCommand;
    }
    port def PassagePort {
        out item passage : PassageSignal;
    }
    port def DisplayPort {
        out item text : DisplayText;
    }

    interface def CardTapInterface {
        end source : CardPort;
        end sink : ~CardPort;
        flow source.card to sink.card;
    }
    interface def CardInfoInterface {
        end source : CardInfoPort;
        end sink : ~CardInfoPort;
        flow source.info to sink.info;
    }
    interface def FareInterface {
        end requester : FarePort;
        end responder : ~FarePort;
        flow requester.inquiry to responder.inquiry;
        flow responder.response to requester.response;
    }
    interface def DoorCommandInterface {
        end source : DoorCommandPort;
        end sink : ~DoorCommandPort;
        flow source.command to sink.command;
    }
    interface def PassageInterface {
        end source : PassagePort;
        end sink : ~PassagePort;
        flow source.passage to sink.passage;
    }
    interface def DisplayInterface {
        end source : DisplayPort;
        end sink : ~DisplayPort;
        flow source.text to sink.text;
    }

    part def CardReader {
        port cardIn : ~CardPort;
        port cardInfoOut : CardInfoPort;
    }
    part def Controller {
        port cardInfoIn : ~CardInfoPort;
        port serverLink : FarePort;
        port doorOut : DoorCommandPort;
        port passageIn : ~PassagePort;
        port displayOut : DisplayPort;
    }
    part def Door {
        port commandIn : ~DoorCommandPort;
        exhibit state doorStates : GateDoorStates;
    }
    part def PassageSensor {
        port passageOut : PassagePort;
    }
    part def Display {
        port textIn : ~DisplayPort;
    }

    part def TicketGate {
        attribute judgementTime : DurationValue default 0.15 [s];
        attribute passTime : DurationValue default 0.8 [s];
        attribute doorClosingTime : DurationValue default 0.3 [s];

        port cardIn : ~CardPort;
        port serverLink : FarePort;

        part reader : CardReader;
        part controller : Controller;
        part door : Door;
        part sensor : PassageSensor;
        part indicator : Display;

        bind cardIn = reader.cardIn;
        bind serverLink = controller.serverLink;

        interface cardInfoLine : CardInfoInterface connect reader.cardInfoOut to controller.cardInfoIn;
        interface doorLine : DoorCommandInterface connect controller.doorOut to door.commandIn;
        interface passageLine : PassageInterface connect sensor.passageOut to controller.passageIn;
        interface displayLine : DisplayInterface connect controller.displayOut to indicator.textIn;
    }

    part def Passenger {
        port card : CardPort;
    }
    part def StationServer {
        port fare : ~FarePort;
    }

    part station {
        part passenger : Passenger;
        part gate : TicketGate;
        part server : StationServer;

        interface tapLine : CardTapInterface connect passenger.card to gate.cardIn;
        interface fareLine : FareInterface connect gate.serverLink to server.fare;
    }
}
