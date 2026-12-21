package ThermostatBehaviorRequirements {
    private import ScalarValues::*;
    private import ThermostatStructure::*;

    state def ThermostatOperation {
        attribute setpointTemperatureCelsius : Real;
        attribute currentTemperatureCelsius : Real;
        attribute powerOn : Boolean;

        entry;

        state Stopped;
        state Standby;
        state Heating;

        transition initialize first Standby;

        transition standbyToHeating from Standby to Heating
            if currentTemperatureCelsius < setpointTemperatureCelsius - 1.0;

        transition heatingToStandby from Heating to Standby
            if currentTemperatureCelsius > setpointTemperatureCelsius + 1.0;

        transition standbyToStopped from Standby to Stopped
            if not powerOn;

        transition heatingToStopped from Heating to Stopped
            if not powerOn;

        transition stoppedToStandby from Stopped to Standby
            if powerOn;
    }

    part thermostatUnderTest : Thermostat;

    requirement def RoomTemperatureRequirement {
        doc /* 室温を設定温度 ±1 °C に保つ。 */
        attribute id : String = "REQ-001";
        subject thermostat : Thermostat;

        require constraint temperatureWithinTolerance {
            thermostat.currentTemperatureCelsius >= thermostat.setpointTemperatureCelsius - 1.0 and
            thermostat.currentTemperatureCelsius <= thermostat.setpointTemperatureCelsius + 1.0
        }
    }

    requirement roomTemperature : RoomTemperatureRequirement {
        subject thermostatUnderTest;
    }

    satisfy requirement roomTemperature by thermostatUnderTest;
}
