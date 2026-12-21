package ElevatorStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import ElevatorDefinitions::*;

    part building : Building {
        attribute :>> floorCount = 10;

        part monitoringCenter : MonitoringCenter;
        part user : User;

        part elevator : ElevatorSystem {
            attribute :>> floorCount = 10;
            attribute capacity : Integer = 15;
            attribute loadLimit : MassValue = 1000 [kg];
            attribute ratedSpeed : SpeedValue = 1.75 [m/s];
            attribute motorPower : PowerValue = 15 [kW];

            part car : Car {
                attribute :>> capacity = 15;
                attribute :>> loadLimit = 1000 [kg];
            }
            part hoist : Hoist {
                attribute :>> motorPower = 15 [kW];
                attribute :>> ratedSpeed = 1.75 [m/s];
            }
            part controlPanel : ControlPanel;
            part doorUnit : DoorUnit;
            part carOperatingPanel : CarOperatingPanel;
            part hallCallButton : HallCallButton[10];
            part safetyGear : SafetyGear;

            // 呼び出しボタン・かご内操作盤 → 制御盤
            interface carCall : CallInterface
                connect source ::> carOperatingPanel.callOut
                to target ::> controlPanel.callIn;
            interface hallCall : CallInterface
                connect source ::> hallCallButton.callOut
                to target ::> controlPanel.callIn;

            // 制御盤 → 巻上機
            interface speedLink : SpeedCommandInterface
                connect source ::> controlPanel.speedOut
                to target ::> hoist.speedIn;

            // 制御盤 → ドア装置
            interface doorLink : DoorCommandInterface
                connect source ::> controlPanel.doorOut
                to target ::> doorUnit.doorIn;
        }

        // 制御盤 ⇔ 監視センター
        interface statusLink : StatusInterface
            connect controller ::> elevator.controlPanel.statusPort
            to center ::> monitoringCenter.statusPort;
    }
}
