package AquariumStructure {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    // 計測値・指令の型
    attribute def TemperatureReading :> ISQ::TemperatureValue;

    item def TemperatureData {
        attribute value : ISQ::TemperatureValue;
    }

    item def HeaterCommand {
        attribute on : Boolean;
    }

    item def LightCommand {
        attribute on : Boolean;
    }

    item def FeedCommand {
        attribute amount : MassValue;
    }

    // ポート定義
    port def TemperatureOutPort {
        out item reading : TemperatureData;
    }
    port def TemperatureInPort {
        in item reading : TemperatureData;
    }
    port def HeaterCmdOutPort {
        out item cmd : HeaterCommand;
    }
    port def HeaterCmdInPort {
        in item cmd : HeaterCommand;
    }
    port def LightCmdOutPort {
        out item cmd : LightCommand;
    }
    port def LightCmdInPort {
        in item cmd : LightCommand;
    }
    port def FeedCmdOutPort {
        out item cmd : FeedCommand;
    }
    port def FeedCmdInPort {
        in item cmd : FeedCommand;
    }

    // インタフェース定義
    interface def TemperatureInterface {
        end source : TemperatureOutPort;
        end target : TemperatureInPort;
    }
    interface def HeaterInterface {
        end source : HeaterCmdOutPort;
        end target : HeaterCmdInPort;
    }
    interface def LightInterface {
        end source : LightCmdOutPort;
        end target : LightCmdInPort;
    }
    interface def FeederInterface {
        end source : FeedCmdOutPort;
        end target : FeedCmdInPort;
    }

    // 部品定義
    part def Controller {
        attribute targetTemperature : TemperatureValue = 25 [SI::degC];
        attribute lightingDuration : DurationValue = 8 [SI::h];
        attribute feedAmount : MassValue = 2 [SI::g];

        port temperatureIn : TemperatureInPort;
        port heaterCmdOut : HeaterCmdOutPort;
        port lightCmdOut : LightCmdOutPort;
        port feedCmdOut : FeedCmdOutPort;
    }

    part def WaterTemperatureSensor {
        attribute measuredTemperature : TemperatureValue;
        port temperatureOut : TemperatureOutPort;
    }

    part def Heater {
        port cmdIn : HeaterCmdInPort;
    }

    part def Light {
        port cmdIn : LightCmdInPort;
    }

    part def AutoFeeder {
        port cmdIn : FeedCmdInPort;
    }

    part def FiltrationPump;

    part def Keeper;

    part def AquariumManagementDevice {
        part controller : Controller;
        part waterTemperatureSensor : WaterTemperatureSensor;
        part heater : Heater;
        part light : Light;
        part autoFeeder : AutoFeeder;
        part filtrationPump : FiltrationPump;

        interface sensorToController : TemperatureInterface
            connect source ::> waterTemperatureSensor.temperatureOut
                to target ::> controller.temperatureIn;
        interface controllerToHeater : HeaterInterface
            connect source ::> controller.heaterCmdOut
                to target ::> heater.cmdIn;
        interface controllerToLight : LightInterface
            connect source ::> controller.lightCmdOut
                to target ::> light.cmdIn;
        interface controllerToFeeder : FeederInterface
            connect source ::> controller.feedCmdOut
                to target ::> autoFeeder.cmdIn;
    }

    part aquarium {
        part device : AquariumManagementDevice;
        part keeper : Keeper;
    }
}
