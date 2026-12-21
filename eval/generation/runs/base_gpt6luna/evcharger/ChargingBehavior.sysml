package ChargingBehavior {
    import ScalarValues::*;
    import ChargingDomain::*;

    action def AuthenticateUser {
        in item user : UserIdentity;
        out item result : AuthenticationResult;
    }

    action def EstablishVehicleCommunication {
        in item vehicleStatus : VehicleChargeStatus;
        out item communicationReady : Boolean;
    }

    action def CheckInsulation {
        out item insulationOK : Boolean;
    }

    action def ControlCurrentAndSupply {
        in item vehicleStatus : VehicleChargeStatus;
        out item deliveredEnergy_kWh : Real;
    }

    action def ChargeBilling {
        in item user : UserIdentity;
        in item energy_kWh : Real;
        out item billingAcknowledgement : BillingAcknowledgement;
    }

    action def ChargeVehicle {
        in item user : UserIdentity;
        in item vehicleStatus : VehicleChargeStatus;
        in attribute targetSOC_pct : Real;
        out item deliveredEnergy_kWh : Real;
        out item billingAcknowledgement : BillingAcknowledgement;

        action authenticate : AuthenticateUser;
        action establishCommunication : EstablishVehicleCommunication;
        action checkInsulation : CheckInsulation;
        action controlCurrentAndSupply : ControlCurrentAndSupply;
        action chargeBilling : ChargeBilling;

        first authenticate
            then establishCommunication
            then checkInsulation
            then controlCurrentAndSupply
            then chargeBilling;

        flow of UserIdentity from user to authenticate.user;
        flow of AuthenticationResult from authenticate.result to establishCommunication;
        flow of VehicleChargeStatus from vehicleStatus to establishCommunication.vehicleStatus;
        flow of Boolean from establishCommunication.communicationReady to checkInsulation;
        flow of Boolean from checkInsulation.insulationOK to controlCurrentAndSupply;
        flow of VehicleChargeStatus from vehicleStatus to controlCurrentAndSupply.vehicleStatus;
        flow of Real from controlCurrentAndSupply.deliveredEnergy_kWh to chargeBilling.energy_kWh;
        flow of UserIdentity from user to chargeBilling.user;
        flow of Real from controlCurrentAndSupply.deliveredEnergy_kWh to deliveredEnergy_kWh;
        flow of BillingAcknowledgement from chargeBilling.billingAcknowledgement to billingAcknowledgement;
    }

    state def ChargerLifecycle {
        state Waiting;
        state Authenticated;
        state ChargePreparation;
        state Charging;
        state Fault;

        transition authenticationAccepted
            first Waiting
            then Authenticated;

        transition communicationEstablished
            first Authenticated
            then ChargePreparation;

        transition insulationConfirmed
            first ChargePreparation
            then Charging;

        transition targetSOCReached
            first Charging
            then Waiting
            if targetSOCReached;

        transition insulationFailureFromWaiting
            first Waiting
            then Fault
            if insulationFault;

        transition insulationFailureFromAuthenticated
            first Authenticated
            then Fault
            if insulationFault;

        transition insulationFailureFromPreparation
            first ChargePreparation
            then Fault
            if insulationFault;

        transition insulationFailureFromCharging
            first Charging
            then Fault
            if insulationFault;
    }
}
