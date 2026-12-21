package Structure {
    import Definitions::*;
    import Behavior::*;

    part def ChargingScene {
        part station : ChargingStation {
            attribute :>> maxOutputPowerKW = 150;
            attribute :>> maxCurrentA = 300;
            attribute :>> efficiencyPercent = 96;
            attribute :>> cableLengthM = 5;

            perform action charge : ChargeVehicle;
            exhibit state stationStates : StationStates;
        }
        part vehicle : ElectricVehicle {
            attribute :>> batteryCapacityKWh = 60;
        }
        part grid : PowerGrid;
        part driver : User;
        part billingServer : BillingServer;

        interface gridConnection : GridPowerInterface
            connect gridEnd ::> grid.feed to converterEnd ::> station.converter.gridIn;
        interface dcConnection : DCSupplyInterface
            connect converterEnd ::> station.converter.dcOut to vehicleEnd ::> vehicle.dcIn;
        interface commConnection : ChargeCommInterface
            connect vehicleEnd ::> vehicle.comm to controllerEnd ::> station.controller.comm;
        interface billingConnection : BillingInterface
            connect terminalEnd ::> station.paymentTerminal.billing to serverEnd ::> billingServer.billing;
    }

    part scene : ChargingScene;
}
