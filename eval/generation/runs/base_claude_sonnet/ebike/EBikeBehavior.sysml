package EBikeBehavior {
    import ScalarValues::*;
    import EBikeDefinitions::*;

    // ---- アクション定義 ----
    action def MeasureInputs {
        out item torque : TorqueReading;
        out item speed : SpeedReading;
    }
    action def DecideAssistRatio {
        in item torque : TorqueReading;
        in item speed : SpeedReading;
        out attribute assistRatio : Real;
    }
    action def ControlMotor {
        in attribute assistRatio : Real;
        out item command : MotorCommand;
    }
    action def ShowRemaining {
        in attribute assistRatio : Real;
        in attribute batteryPercent : Real;
        out item info : DisplayInfo;
    }

    // 走行をアシストする
    action def AssistRide {
        in attribute batteryPercent : Real;
        out item motorCommand : MotorCommand;
        out item displayInfo : DisplayInfo;

        action measure : MeasureInputs;
        action decide : DecideAssistRatio;
        action control : ControlMotor;
        action show : ShowRemaining;

        flow measure.torque to decide.torque;
        flow measure.speed to decide.speed;
        flow decide.assistRatio to control.assistRatio;
        flow decide.assistRatio to show.assistRatio;

        bind show.batteryPercent = batteryPercent;
        bind motorCommand = control.command;
        bind displayInfo = show.info;

        first start;
        then measure;
        then decide;
        then control;
        then show;
        then done;
    }

    // ---- 状態機械 ----
    item def OverSpeedEvent;
    item def BatteryEmptyEvent;
    item def PedalEvent;
    item def SpeedNormalEvent;
    item def ChargerConnectedEvent;
    item def ChargerRemovedEvent;
    item def FaultEvent;
    item def ResetEvent;

    state def AssistStateMachine {
        entry; then stopped;

        state stopped;
        state assisting;
        state assistSuspended;   // アシスト停止（速度超過）
        state charging;
        state fault;

        transition stopped_to_assisting
            first stopped
            accept pedalStart : PedalEvent
            then assisting;

        transition assisting_to_suspended
            first assisting
            accept overSpeed : OverSpeedEvent
            then assistSuspended;

        transition suspended_to_assisting
            first assistSuspended
            accept speedNormal : SpeedNormalEvent
            then assisting;

        transition assisting_to_stopped
            first assisting
            accept batteryEmpty : BatteryEmptyEvent
            then stopped;

        transition suspended_to_stopped
            first assistSuspended
            accept batteryEmptyWhileSuspended : BatteryEmptyEvent
            then stopped;

        transition stopped_to_charging
            first stopped
            accept chargerConnected : ChargerConnectedEvent
            then charging;

        transition charging_to_stopped
            first charging
            accept chargerRemoved : ChargerRemovedEvent
            then stopped;

        transition assisting_to_fault
            first assisting
            accept faultDetected : FaultEvent
            then fault;

        transition suspended_to_fault
            first assistSuspended
            accept faultDetectedSuspended : FaultEvent
            then fault;

        transition stopped_to_fault
            first stopped
            accept faultDetectedStopped : FaultEvent
            then fault;

        transition fault_to_stopped
            first fault
            accept resetFault : ResetEvent
            then stopped;
    }
}
