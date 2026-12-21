package ParkingPaymentBehavior {
    private import ScalarValues::*;
    private import ParkingPaymentStructure::*;

    action def AcceptSpaceNumber {
        out spaceNumber : Integer;
    }

    action def CalculateParkingFee {
        in parkingDurationMinutes : Real;
        in rateYenPer30Min : Real;
        in maxFeeYen : Real;
        out feeYen : Real;
    }

    action def ReceivePayment {
        in feeYen : Real;
        out paidAmountYen : Real;
    }

    action def LowerLockPlate {
        in spaceNumber : Integer;
    }

    action def PrintReceipt {
        in feeYen : Real;
    }

    action def SettleParkingFee {
        in parkingDurationMinutes : Real;
        in rateYenPer30Min : Real;
        in maxFeeYen : Real;
        out feeYen : Real;

        action acceptSpaceNumber : AcceptSpaceNumber;
        action calculateFee : CalculateParkingFee;
        action receivePayment : ReceivePayment;
        action lowerLockPlate : LowerLockPlate;
        action printReceipt : PrintReceipt;

        flow of parkingDurationMinutes
            from parkingDurationMinutes
            to calculateFee.parkingDurationMinutes;
        flow of rateYenPer30Min
            from rateYenPer30Min
            to calculateFee.rateYenPer30Min;
        flow of maxFeeYen
            from maxFeeYen
            to calculateFee.maxFeeYen;

        flow of spaceNumber
            from acceptSpaceNumber.spaceNumber
            to lowerLockPlate.spaceNumber;

        flow of feeYen
            from calculateFee.feeYen
            to receivePayment.feeYen;
        flow of feeYen
            from calculateFee.feeYen
            to printReceipt.feeYen;
        flow of feeYen
            from calculateFee.feeYen
            to feeYen;

        then acceptSpaceNumber
            then calculateFee
            then receivePayment
            then lowerLockPlate
            then printReceipt;
    }

    calc def ParkingFeeCalculation {
        in parkingDurationMinutes : Real;
        in rateYenPer30Min : Real;
        in maxFeeYen : Real;

        return feeYen : Real =
            min(ceil(parkingDurationMinutes / 30.0) * rateYenPer30Min, maxFeeYen);
    }

    part paymentMachine : PaymentMachine {
        perform action settleParking : SettleParkingFee;
    }
}
