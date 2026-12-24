package IncubatorStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import IncubatorDefinitions::*;
    private import IncubatorBehavior::*;

    part def Incubator {
        attribute setAirTemperature : ThermodynamicTemperatureValue default = 34.0 [SI::'°C'];
        attribute setSkinTemperature : ThermodynamicTemperatureValue default = 36.5 [SI::'°C'];
        attribute setRelativeHumidity : Real default = 60.0;
        attribute controlMode : ControlMode default = ControlMode::airMode;
        attribute measuredAirTemperature : ThermodynamicTemperatureValue;
        attribute measuredSkinTemperature : ThermodynamicTemperatureValue;
        attribute measuredRelativeHumidity : Real;
        attribute skinSensorAttached : Boolean;
        attribute overTemperatureAlarmDelay : DurationValue;

        part hood : Hood;
        part heater : Heater;
        part humidifier : Humidifier;
        part fan : Fan;
        part skinSensor : SkinTemperatureSensor;
        part airSensor : AirTemperatureSensor;
        part humiditySensor : HumiditySensor;
        part controller : Controller;
        part alarm : Alarm;
        part panel : OperatorPanel;

        interface airMeasurement : TemperatureInterface
            connect airSensor.measurement to controller.airTemperatureInput;
        interface skinMeasurement : SkinTemperatureInterface
            connect skinSensor.measurement to controller.skinTemperatureInput;
        interface humidityMeasurement : HumidityInterface
            connect humiditySensor.measurement to controller.humidityInput;
        interface heaterDrive : HeaterDriveInterface
            connect controller.heaterOutput to heater.command;
        interface humidifierDrive : HumidifierDriveInterface
            connect controller.humidifierOutput to humidifier.command;
        interface fanDrive : FanDriveInterface
            connect controller.fanOutput to fan.command;
        interface panelExchange : PanelInterface
            connect panel.controlLink to controller.panelLink;
        interface alarmSignal : AlarmInterface
            connect controller.alarmOutput to alarm.alarmInput;

        perform action maintainEnvironment : MaintainEnvironment {
            in sensedAirTemperature = measuredAirTemperature;
            in sensedSkinTemperature = measuredSkinTemperature;
            in sensedHumidity = measuredRelativeHumidity;
            in skinSensorAttached = Incubator::skinSensorAttached;
            in mode = controlMode;
            in setAirTemperature = Incubator::setAirTemperature;
            in setSkinTemperature = Incubator::setSkinTemperature;
            in setHumidity = setRelativeHumidity;
        }

        exhibit state operatingStates : IncubatorStates;
    }

    part def IncubatorContext {
        part incubator : Incubator;
        part nurse : Nurse;
        part newborn : Newborn;
        part hospitalSystem : HospitalMonitoringSystem;

        interface nurseOperation : OperationInterface
            connect nurse.operation to incubator.panel.operation;
        interface skinContact : SkinContactInterface
            connect newborn.skin to incubator.skinSensor.contact;
        interface hospitalRecord : RecordInterface
            connect incubator.controller.recordOutput to hospitalSystem.recordInput;
    }

    part incubatorContext : IncubatorContext;
}
