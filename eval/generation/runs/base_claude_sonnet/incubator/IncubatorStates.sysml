package IncubatorStates {
    import IncubatorDefinitions::*;
    import ScalarValues::*;

    attribute def PowerOnEvent;
    attribute def PreheatDone;
    attribute def SkinSensorDetached;
    attribute def SkinSensorAttached;
    attribute def AlarmCleared;
    attribute def StopRequest;
    attribute def StartRequest;
    attribute def SwitchToSkin;
    attribute def SwitchToAir;

    state def IncubatorStateMachine {
        entry action initialize;

        state preparing;       // 準備中（予熱）
        state airControl;      // 器内温制御
        state skinControl;     // 皮膚温制御
        state alarming;        // 警報
        state stopped;         // 停止

        transition initial
            first initialize
            then preparing;

        transition preheatComplete
            first preparing
            accept PreheatDone
            then airControl;

        transition toSkin
            first airControl
            accept SwitchToSkin
            then skinControl;

        transition toAir
            first skinControl
            accept SwitchToAir
            then airControl;

        transition skinDetached
            first skinControl
            accept SkinSensorDetached
            then alarming;

        transition alarmFromAir
            first airControl
            accept SkinSensorDetached
            then alarming;

        transition alarmCleared
            first alarming
            accept AlarmCleared
            then airControl;

        transition stopFromAir
            first airControl
            accept StopRequest
            then stopped;

        transition stopFromSkin
            first skinControl
            accept StopRequest
            then stopped;

        transition stopFromAlarm
            first alarming
            accept StopRequest
            then stopped;

        transition restart
            first stopped
            accept StartRequest
            then preparing;
    }

    part incubatorStates : Incubator {
        exhibit state operation : IncubatorStateMachine;
    }
}
