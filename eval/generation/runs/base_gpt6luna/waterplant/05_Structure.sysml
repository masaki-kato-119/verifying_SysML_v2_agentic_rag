package Structure {
    private import Definitions::*;
    private import Behavior::*;
    private import States::*;
    private import Requirements::*;

    part def IntakePump {
        port inlet : IntakeWaterPort;
        port operationCommand : CommandInputPort;
    }

    part def CoagulationSedimentationTank;

    part def RapidFilterBasin;

    part def ChlorineDosingUnit {
        port operationCommand : CommandInputPort;
    }

    part def ClearWaterReservoir {
        port outlet : TreatedWaterOutputPort;
    }

    part def TurbidityMeter {
        port measurement : MeasurementOutputPort;
    }

    part def ResidualChlorineMeter {
        port measurement : MeasurementOutputPort;
    }

    part def CentralMonitoringPanel {
        port turbidityInput : MeasurementInputPort;
        port residualChlorineInput : MeasurementInputPort;
        port pumpCommand : CommandOutputPort;
        port dosingCommand : CommandOutputPort;
        port operatorAction : OperatorActionInputPort;
        port alarmOutput : AlarmOutputPort;
    }

    part def WaterTreatmentPlant {
        attribute treatmentCapacityM3PerDay : Real; // m³/日
        attribute filtrationRateMPerDay : Real;     // m/日
        attribute chlorineDoseMgPerL : Real;        // mg/L
        attribute clearWaterCapacityM3 : Real;      // m³
        attribute maximumTurbidityDegree : Real;    // 度

        part river : River;
        part distributionNetwork : DistributionNetwork;
        part operator : Operator;

        part intakePump : IntakePump;
        part coagulationSedimentationTank : CoagulationSedimentationTank;
        part rapidFilterBasin : RapidFilterBasin;
        part chlorineDosingUnit : ChlorineDosingUnit;
        part clearWaterReservoir : ClearWaterReservoir;
        part turbidityMeter : TurbidityMeter;
        part residualChlorineMeter : ResidualChlorineMeter;
        part centralMonitoringPanel : CentralMonitoringPanel;

        port riverOutlet : RiverWaterPort;
        port distributionInlet : TreatedWaterInputPort;
        port operatorActionOutput : OperatorActionOutputPort;
        port operatorAlarmInput : AlarmInputPort;

        perform purification : PurifyRawWater;
        state operatingState : PlantOperatingStates;

        interface rawWaterLink : RawWaterInterface
            connect riverOutlet to intakePump.inlet;

        interface turbidityMeasurementLink : MeasurementInterface
            connect turbidityMeter.measurement to centralMonitoringPanel.turbidityInput;

        interface chlorineMeasurementLink : MeasurementInterface
            connect residualChlorineMeter.measurement to centralMonitoringPanel.residualChlorineInput;

        interface pumpCommandLink : OperationCommandInterface
            connect centralMonitoringPanel.pumpCommand to intakePump.operationCommand;

        interface dosingCommandLink : OperationCommandInterface
            connect centralMonitoringPanel.dosingCommand to chlorineDosingUnit.operationCommand;

        interface treatedWaterLink : TreatedWaterInterface
            connect clearWaterReservoir.outlet to distributionInlet;

        interface operatorActionLink : OperatorActionInterface
            connect operatorActionOutput to centralMonitoringPanel.operatorAction;

        interface alarmLink : AlarmInterface
            connect centralMonitoringPanel.alarmOutput to operatorAlarmInput;

        satisfy TreatedWaterTurbidityRequirement;
        satisfy ResidualChlorineRequirement;
        satisfy TreatmentCapacityRequirement;

        verify TreatedWaterTurbidityRequirement by TurbidityVerification;
    }
}
