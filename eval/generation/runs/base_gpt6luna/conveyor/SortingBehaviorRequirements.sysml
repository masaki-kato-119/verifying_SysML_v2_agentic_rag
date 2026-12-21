package SortingBehaviorRequirements {
    private import ScalarValues::*;
    private import SortingStructure::*;

    action def ReadBarcode {
        in parcel : Parcel;
        out barcode : BarcodeData;
    }

    action def QueryDestination {
        in barcode : BarcodeData;
        out destination : DestinationCode;
    }

    action def SwitchGate {
        in destination : DestinationCode;
        out command : SwitchCommand;
    }

    action def SortParcel {
        in parcel : Parcel;
        out destination : DestinationCode;
        out command : SwitchCommand;

        action read : ReadBarcode;
        action query : QueryDestination;
        action switchGate : SwitchGate;

        flow of Parcel from parcel to read.parcel;
        flow of BarcodeData from read.barcode to query.barcode;
        flow of DestinationCode from query.destination to switchGate.destination;
        flow of DestinationCode from query.destination to destination;
        flow of SwitchCommand from switchGate.command to command;

        first read then query then switchGate;
    }

    requirement <'REQ-CAP-001'> throughputRequirement {
        subject system : SortingLine;
        require constraint capacityAtLeast1200 {
            system.capacity_items_per_hour >= 1200;
        }
    }

    verification def ThroughputVerification {
        subject system : SortingLine;
        objective {
            assert constraint capacityMeetsRequirement {
                system.capacity_items_per_hour >= 1200;
            }
        }
    }

    part def SortingLineSystem {
        part line : SortingLine;

        perform action sortParcel : SortParcel;

        satisfy throughputRequirement by line;

        verification throughputCheck : ThroughputVerification {
            subject system = line;
            verify requirement throughputRequirement;
        }
    }
}
