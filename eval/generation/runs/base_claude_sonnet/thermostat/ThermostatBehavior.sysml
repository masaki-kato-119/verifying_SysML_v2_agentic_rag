package ThermostatBehavior {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import ThermostatStructure::*;

    // 電源オフのイベント
    attribute def PowerOff;

    // 運転の状態機械を持つサーモスタット
    part thermostatUnit : Thermostat {
        exhibit state operation {
            entry action initial;

            then state stopped;
            state standby;
            state heating;

            transition initialToStandby
                first stopped
                then standby;

            transition standbyToHeating
                first standby
                if currentTemperature < setTemperature - 1 [SI::'°C']
                then heating;

            transition heatingToStandby
                first heating
                if currentTemperature > setTemperature + 1 [SI::'°C']
                then standby;

            transition standbyToStopped
                first standby
                accept PowerOff
                then stopped;

            transition heatingToStopped
                first heating
                accept PowerOff
                then stopped;
        }
    }

    // 要求
    requirement def <'REQ-001'> KeepRoomTemperature {
        doc /* 室温を設定温度 ±1 °C に保つ */
        subject thermostat : Thermostat;
        require constraint tempWithinBand {
            thermostat.currentTemperature >= thermostat.setTemperature - 1 [SI::'°C'] and
            thermostat.currentTemperature <= thermostat.setTemperature + 1 [SI::'°C']
        }
    }

    requirement keepRoomTemperature : KeepRoomTemperature {
        subject thermostat : Thermostat = thermostatUnit;
    }

    satisfy keepRoomTemperature by thermostatUnit;
}
