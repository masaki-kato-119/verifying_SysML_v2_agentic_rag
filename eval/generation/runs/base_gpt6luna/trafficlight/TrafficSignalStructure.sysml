package TrafficSignalStructure {
    private import ISQ::*;
    private import SI::*;

    enum def VehicleLampIndication {
        enum Green;
        enum Yellow;
        enum Red;
    }

    enum def PedestrianLampIndication {
        enum Walk;
        enum Flashing;
        enum Stop;
    }

    item def PedestrianRequest;

    item def VehicleLampCommand {
        attribute indication : VehicleLampIndication;
    }

    item def PedestrianLampCommand {
        attribute indication : PedestrianLampIndication;
    }

    port def ButtonRequestPort {
        out item request : PedestrianRequest;
    }

    port def ControllerRequestPort {
        in item request : PedestrianRequest;
    }

    port def ControllerVehicleLampPort {
        out item command : VehicleLampCommand;
    }

    port def VehicleLampCommandPort {
        in item command : VehicleLampCommand;
    }

    port def ControllerPedestrianLampPort {
        out item command : PedestrianLampCommand;
    }

    port def PedestrianLampCommandPort {
        in item command : PedestrianLampCommand;
    }

    interface def ButtonControllerInterface {
        end port button : ButtonRequestPort;
        end port controller : ControllerRequestPort;
        flow of PedestrianRequest from button.request to controller.request;
    }

    interface def VehicleLampInterface {
        end port controller : ControllerVehicleLampPort;
        end port lamp : VehicleLampCommandPort;
        flow of VehicleLampCommand from controller.command to lamp.command;
    }

    interface def PedestrianLampInterface {
        end port controller : ControllerPedestrianLampPort;
        end port lamp : PedestrianLampCommandPort;
        flow of PedestrianLampCommand from controller.command to lamp.command;
    }

    part def PushButton {
        port requestPort : ButtonRequestPort;
    }

    part def VehicleSignalLamp {
        port commandPort : VehicleLampCommandPort;
    }

    part def PedestrianSignalLamp {
        port commandPort : PedestrianLampCommandPort;
    }

    part def TrafficController {
        port requestPort : ControllerRequestPort;
        port vehicleLampCommandPort : ControllerVehicleLampPort;
        port pedestrianLampCommandPort : ControllerPedestrianLampPort;
    }

    part def TrafficSignalSystem {
        attribute vehicleBlueDuration : ISQ::TimeValue = 30 [s];
        attribute vehicleYellowDuration : ISQ::TimeValue = 3 [s];
        attribute pedestrianWalkDuration : ISQ::TimeValue = 10 [s];

        part controller : TrafficController;
        part vehicleLamp : VehicleSignalLamp;
        part pedestrianLamp : PedestrianSignalLamp;
        part pushButton : PushButton;

        interface buttonToController : ButtonControllerInterface
            connect pushButton.requestPort to controller.requestPort;

        interface controllerToVehicleLamp : VehicleLampInterface
            connect controller.vehicleLampCommandPort to vehicleLamp.commandPort;

        interface controllerToPedestrianLamp : PedestrianLampInterface
            connect controller.pedestrianLampCommandPort to pedestrianLamp.commandPort;
    }
}
