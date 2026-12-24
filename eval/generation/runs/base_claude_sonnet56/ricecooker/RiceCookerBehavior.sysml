package RiceCookerBehavior {
    private import ScalarValues::*;
    private import SI::*;
    private import RiceCookerStructure::*;

    attribute def Start;
    attribute def BoilDetected;
    attribute def Finish;
    attribute def Cancel;

    state def CookingStates {
        entry; then standby;

        state standby;
        state soaking;
        state heating;
        state steaming;
        state keepingWarm;

        transition standby_to_soaking
            first standby
            accept Start
            then soaking;

        transition soaking_to_heating
            first soaking
            accept after 30 [min]
            then heating;

        transition heating_to_steaming
            first heating
            accept BoilDetected
            then steaming;

        transition steaming_to_keepingWarm
            first steaming
            accept Finish
            then keepingWarm;

        transition soaking_cancel
            first soaking
            accept Cancel
            then standby;

        transition heating_cancel
            first heating
            accept Cancel
            then standby;

        transition steaming_cancel
            first steaming
            accept Cancel
            then standby;

        transition keepingWarm_cancel
            first keepingWarm
            accept Cancel
            then standby;
    }

    requirement def <'REQ-RC-001'> KeepWarmTemperatureRequirement {
        doc /* 保温温度を 70〜75 °C に保つ */

        subject cooker : RiceCooker;

        require constraint {
            cooker.keepWarmTemperature >= 70 ['°C'] and
            cooker.keepWarmTemperature <= 75 ['°C']
        }
    }

    part riceCookerContext {
        part user : User;

        part riceCooker : RiceCooker {
            attribute :>> cookingCapacityGo = 5.5;
            attribute :>> keepWarmTemperature = 73 ['°C'];
            part :>> heater {
                attribute :>> outputPower = 1200 [W];
            }

            exhibit state cooking : CookingStates;
        }

        connection operation connect user to riceCooker.panel;

        requirement keepWarmRequirement : KeepWarmTemperatureRequirement;

        satisfy keepWarmRequirement by riceCooker;
    }
}
