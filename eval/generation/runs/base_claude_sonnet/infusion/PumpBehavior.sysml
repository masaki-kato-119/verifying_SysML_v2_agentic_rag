package PumpBehavior {
    import ScalarValues::*;
    import PumpDefinitions::*;
    import PumpStructure::*;

    // 計算: 投与完了までの時間（h）= 総量(mL) / 流量(mL/h)
    calc def InfusionTime {
        in totalVolume : Real;   // mL
        in flowRate : Real;      // mL/h
        return time : Real = totalVolume / flowRate;   // h
    }

    // 各ステップのアクション
    action def ReceiveSetting {
        in item rawSetting : InfusionSetting;
        out item setting : InfusionSetting;
    }
    action def ComputeFlow {
        in item setting : InfusionSetting;
        out item command : SpeedCommand;
    }
    action def DrivePump {
        in item command : SpeedCommand;
        out item delivered : DoseRecord;
    }
    action def RecordDose {
        in item delivered : DoseRecord;
        out item record : DoseRecord;
    }

    // 「輸液する」アクション
    action def Infuse {
        in item inputSetting : InfusionSetting;
        out item doseRecord : DoseRecord;

        action receiveSetting : ReceiveSetting;
        action computeFlow : ComputeFlow;
        action drivePump : DrivePump;
        action recordDose : RecordDose;

        first start;
        then receiveSetting;
        then computeFlow;
        then drivePump;
        then recordDose;
        then done;

        bind receiveSetting.rawSetting = inputSetting;
        flow from receiveSetting.setting to computeFlow.setting;
        flow from computeFlow.command to drivePump.command;
        flow from drivePump.delivered to recordDose.delivered;
        bind doseRecord = recordDose.record;
    }

    // 制御器が輸液を実行する
    part pumpBehaviorOwner {
        perform action infuse : Infuse;
    }

    // ポンプの状態機械
    state def PumpStates {
        entry action initialize;
        then stopped;

        state stopped;
        state configuring;
        state infusing;
        state paused;
        state alarming;

        transition stopped_to_configuring
            first stopped
            accept startSetting : SettingStarted
            then configuring;

        transition configuring_to_infusing
            first configuring
            accept confirmed : SettingConfirmed
            then infusing;

        transition infusing_to_paused
            first infusing
            accept pauseRequest : PauseRequested
            then paused;

        transition paused_to_infusing
            first paused
            accept resumeRequest : ResumeRequested
            then infusing;

        transition infusing_to_alarm_bubble
            first infusing
            accept bubble : BubbleDetected
            then alarming;

        transition infusing_to_alarm_occlusion
            first infusing
            accept occlusion : OcclusionDetected
            then alarming;

        transition alarming_to_stopped
            first alarming
            accept acknowledged : AlarmAcknowledged
            then stopped;

        transition infusing_to_stopped
            first infusing
            accept completed : InfusionCompleted
            then stopped;
    }

    // 信号
    item def SettingStarted;
    item def SettingConfirmed;
    item def PauseRequested;
    item def ResumeRequested;
    item def BubbleDetected;
    item def OcclusionDetected;
    item def AlarmAcknowledged;
    item def InfusionCompleted;

    part pumpStateOwner {
        exhibit state pumpStates : PumpStates;
    }
}
