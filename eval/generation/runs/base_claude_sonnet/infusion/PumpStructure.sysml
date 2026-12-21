package PumpStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import PumpDefinitions::*;

    part pumpSystem {
        part pump : InfusionPump {
            attribute :>> flowRange : FlowRateRange {
                attribute :>> minFlow = 1.0;
                attribute :>> maxFlow = 999.0;
            }
            attribute :>> flowAccuracy = 5.0;
            attribute :>> batteryLife = 8.0;
            attribute :>> mass = 2.5 [kg];
            attribute :>> alarmVolume = 70.0;

            part mechanism : PumpMechanism;
            part motor : Motor;
            part bubbleSensor : BubbleSensor;
            part occlusionSensor : OcclusionSensor;
            part controller : Controller;
            part panel : OperatorPanel;
            part alarm : Alarm {
                attribute :>> volume = 70.0;
            }

            interface settingLink : SettingInterface connect
                operatorSide ::> panel.settingPort to controllerSide ::> controller.uiPort;
            interface speedLink : SpeedCommandInterface connect
                controllerSide ::> controller.motorCmd to motorSide ::> motor.speedIn;
            interface bubbleLink : DetectionInterface connect
                sensorSide ::> bubbleSensor.detectOut to controllerSide ::> controller.bubbleIn;
            interface occlusionLink : DetectionInterface connect
                sensorSide ::> occlusionSensor.detectOut to controllerSide ::> controller.occlusionIn;
        }

        part nurse : Nurse;
        part hospitalNetwork : HospitalNetwork;

        interface recordLink : RecordInterface connect
            controllerSide ::> pump.controller.recordOut to networkSide ::> hospitalNetwork.recordIn;
    }
}
