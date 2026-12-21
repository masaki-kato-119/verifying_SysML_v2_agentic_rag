package WindTurbineStructure {
    private import ScalarValues::*;
    private import WindTurbineDefinitions::*;
    private import WindTurbineBehavior::*;

    part def WindFarmSystem {
        part turbine : WindTurbineAssembly;
        part grid : PowerGrid;
        part monitoringCenter : RemoteMonitoringCenter;

        // 発電機 → 送電網
        interface powerLink : PowerInterface
            connect source ::> turbine.nacelle.generator.powerOut
            to target ::> grid.powerIn;

        // 制御器 ⇔ 遠隔監視センター
        interface monitoringLink : MonitoringInterface
            connect controllerSide ::> turbine.pitchController.monitoring
            to centerSide ::> monitoringCenter.monitoring;
    }

    part def WindTurbineAssembly :> WindTurbine {
        attribute :>> ratedPower = 3.0;
        attribute :>> rotorDiameter = 100.0;
        attribute :>> ratedWindSpeed = 12.0;
        attribute :>> cutOutWindSpeed = 25.0;
        attribute :>> pitchAngleMin = 0.0;
        attribute :>> pitchAngleMax = 90.0;

        part rotor : Rotor;
        part pitchDrive : PitchDrive;
        part nacelle : Nacelle;
        part pitchController : PitchController;

        // 風速計 → ピッチ制御器
        interface windLink : WindSpeedInterface
            connect source ::> nacelle.anemometer.windOut
            to target ::> pitchController.windIn;

        // ピッチ制御器 → ピッチ駆動装置
        interface pitchLink : PitchCommandInterface
            connect source ::> pitchController.pitchOut
            to target ::> pitchDrive.commandIn;

        // 出力調整の割り当て
        perform action adjustPower : AdjustPower;

        // 運転状態
        exhibit state operating : OperatingStates;
    }

    part windFarm : WindFarmSystem;
}
