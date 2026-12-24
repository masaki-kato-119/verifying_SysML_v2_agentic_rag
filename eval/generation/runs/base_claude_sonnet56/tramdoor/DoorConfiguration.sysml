package DoorConfiguration {
    private import DoorStructure::*;
    private import DoorBehavior::*;
    private import DoorStateMachine::*;

    part tram : TramContext {
        part :>> doorSystem {
            perform action serveStop : ServeStop;

            part :>> controller {
                perform serveStop.confirmStop;
                perform serveStop.notifyClosed;
                exhibit state doorStates : DoorStates {
                    in :>> vehicleSpeed = doorSystem.vehicleSpeed;
                }
            }
            part :>> motor {
                perform serveStop.openDoor;
                perform serveStop.closeDoor;
            }
            part :>> announcer {
                perform serveStop.announceClosing;
            }
        }
        part :>> passengers {
            perform doorSystem.serveStop.waitForBoarding;
        }
    }
}
