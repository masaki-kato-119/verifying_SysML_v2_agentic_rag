package TrafficLightStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    port def CrossingRequestPort {
        out item request : Boolean;
    }
    port def CrossingRequestReceptor {
        in item request : Boolean;
    }
    port def LampCommandPort {
        out item lampOn : Boolean;
    }
    port def LampCommandReceptor {
        in item lampOn : Boolean;
    }

    interface def RequestInterface {
        end source : CrossingRequestPort;
        end target : CrossingRequestReceptor;
    }

    interface def LampCommandInterface {
        end source : LampCommandPort;
        end target : LampCommandReceptor;
    }

    part def PushButton {
        port requestOut : CrossingRequestPort;
    }

    part def VehicleLamp {
        port commandIn : LampCommandReceptor;
    }

    part def PedestrianLamp {
        port commandIn : LampCommandReceptor;
    }

    part def Controller {
        attribute greenTime : TimeValue = 20 [s];
        attribute yellowTime : TimeValue = 3 [s];
        attribute pedestrianGreenTime : TimeValue = 10 [s];
        attribute blinkTime : TimeValue = 5 [s];

        port requestIn : CrossingRequestReceptor;
        port vehicleCommandOut : LampCommandPort;
        port pedestrianCommandOut : LampCommandPort;
    }

    part def TrafficLightSystem {
        part controller : Controller;
        part vehicleLamp : VehicleLamp;
        part pedestrianLamp : PedestrianLamp;
        part pushButton : PushButton;

        interface buttonToController : RequestInterface
            connect source ::> pushButton.requestOut to target ::> controller.requestIn;
        interface controllerToVehicleLamp : LampCommandInterface
            connect source ::> controller.vehicleCommandOut to target ::> vehicleLamp.commandIn;
        interface controllerToPedestrianLamp : LampCommandInterface
            connect source ::> controller.pedestrianCommandOut to target ::> pedestrianLamp.commandIn;
    }
}
