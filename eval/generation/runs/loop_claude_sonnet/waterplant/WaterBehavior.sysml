package WaterBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import WaterDefs::*;

    action def TakeIn {
        in item rawWater : Water;
        out item intakeWater : Water;
    }
    action def Coagulate {
        in item intakeWater : Water;
        out item settledWater : Water;
    }
    action def Filtrate {
        in item settledWater : Water;
        out item filteredWater : Water;
    }
    action def Disinfect {
        in item filteredWater : Water;
        out item disinfectedWater : Water;
    }
    action def CheckAndDeliver {
        in item disinfectedWater : Water;
        out item treatedWater : Water;
    }

    action def PurifyRawWater {
        in item rawWater : Water;
        out item treatedWater : Water;

        first start;
        then action takeIn : TakeIn {
            in item :>> rawWater = PurifyRawWater::rawWater;
        }
        then action coagulate : Coagulate;
        then action filtrate : Filtrate;
        then action disinfect : Disinfect;
        then action checkAndDeliver : CheckAndDeliver;
        then done;

        flow takeIn.intakeWater to coagulate.intakeWater;
        flow coagulate.settledWater to filtrate.settledWater;
        flow filtrate.filteredWater to disinfect.filteredWater;
        flow disinfect.disinfectedWater to checkAndDeliver.disinfectedWater;
        bind treatedWater = checkAndDeliver.treatedWater;
    }

    state def PlantStates {
        in attribute headLoss : LengthValue;
        in attribute rawTurbidity : Real;
        attribute headLossLimit : LengthValue default 2.0 [m];
        attribute rawTurbidityLimit : Real default 10.0;

        entry; then stopped;
        state stopped;
        state normalOperation;
        state backwashing;
        state highTurbidityOperation;
        state abnormal;

        transition startUp first stopped accept StartSignal then normalOperation;
        transition startBackwash first normalOperation if headLoss >= headLossLimit then backwashing;
        transition endBackwash first backwashing accept BackwashComplete then normalOperation;
        transition enterHighTurbidity first normalOperation if rawTurbidity > rawTurbidityLimit then highTurbidityOperation;
        transition leaveHighTurbidity first highTurbidityOperation if rawTurbidity <= rawTurbidityLimit then normalOperation;
        transition backwashInHighTurbidity first highTurbidityOperation if headLoss >= headLossLimit then backwashing;
        transition stopNormal first normalOperation accept StopSignal then stopped;
        transition stopBackwash first backwashing accept StopSignal then stopped;
        transition stopHighTurbidity first highTurbidityOperation accept StopSignal then stopped;
        transition faultNormal first normalOperation accept FaultSignal then abnormal;
        transition faultBackwash first backwashing accept FaultSignal then abnormal;
        transition faultHighTurbidity first highTurbidityOperation accept FaultSignal then abnormal;
        transition recover first abnormal accept RecoverySignal then stopped;
    }
}
