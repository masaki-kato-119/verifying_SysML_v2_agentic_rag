package PumpStates {
    private import PumpDefinitions::*;

    event def StartRequested;
    event def SettingsConfirmed;
    event def PauseRequested;
    event def ResumeRequested;
    event def InfusionCompleted;
    event def BubbleDetected;
    event def OcclusionDetected;
    event def AlarmCleared;

    state def PumpStateMachine {
        state Stopped;
        state Setting;
        state Infusing;
        state Paused;
        state Alarm;

        transition beginSetting
            first Stopped
            accept StartRequested
            then Setting;

        transition startInfusion
            first Setting
            accept SettingsConfirmed
            then Infusing;

        transition pauseInfusion
            first Infusing
            accept PauseRequested
            then Paused;

        transition resumeInfusion
            first Paused
            accept ResumeRequested
            then Infusing;

        transition completeInfusion
            first Infusing
            accept InfusionCompleted
            then Stopped;

        transition bubbleAlarm
            first Infusing
            accept BubbleDetected
            then Alarm;

        transition occlusionAlarm
            first Infusing
            accept OcclusionDetected
            then Alarm;

        transition clearAlarm
            first Alarm
            accept AlarmCleared
            then Stopped;
    }
}
