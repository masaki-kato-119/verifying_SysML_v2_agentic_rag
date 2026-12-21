package ParkingBehavior {
    import ScalarValues::*;
    import ParkingStructure::*;

    calc def ParkingFee {
        in parkedMinutes : Integer;
        in ratePer30Min : Integer;
        in maxFee : Integer;
        return fee : Integer =
            if ((parkedMinutes + 29) / 30) * ratePer30Min > maxFee
                ? maxFee
                : ((parkedMinutes + 29) / 30) * ratePer30Min;
    }

    action def SettleFare {
        in item spaceNumber : Integer;
        in item parkedMinutes : Integer;
        in item payment : Integer;
        out item receipt : Integer;

        action acceptSpaceNumber {
            in item inSpace : Integer;
            out item space : Integer;
        }
        action calculateFare {
            in item space : Integer;
            in item minutes : Integer;
            out item fare : Integer;
        }
        action receivePayment {
            in item fare : Integer;
            in item paid : Integer;
            out item paidAmount : Integer;
        }
        action lowerLockPlate {
            in item space : Integer;
            in item paidAmount : Integer;
        }
        action issueReceipt {
            in item paidAmount : Integer;
            out item receiptOut : Integer;
        }

        bind acceptSpaceNumber.inSpace = spaceNumber;
        bind calculateFare.minutes = parkedMinutes;
        bind receivePayment.paid = payment;
        bind receipt = issueReceipt.receiptOut;

        first start;
        then acceptSpaceNumber;
        then calculateFare;
        then receivePayment;
        then lowerLockPlate;
        then issueReceipt;
        then done;

        flow acceptSpaceNumber.space to calculateFare.space;
        flow acceptSpaceNumber.space to lowerLockPlate.space;
        flow calculateFare.fare to receivePayment.fare;
        flow receivePayment.paidAmount to lowerLockPlate.paidAmount;
        flow receivePayment.paidAmount to issueReceipt.paidAmount;
    }

    part parkingSystem : ParkingSystem {
        part :>> fareMachine {
            perform action settleFare : SettleFare;
        }
    }
}
