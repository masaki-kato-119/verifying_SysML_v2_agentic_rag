package KettleBehavior {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import KettleStructure::*;

    item def SwitchOn;
    item def KeepWarmSelected;
    item def DryHeatingDetected;

    state def KettleStates {
        doc /* 保温への遷移条件は仕様に無いため、保温の選択信号で入ると仮定する。 */
        in attribute temperature : CelsiusTemperatureValue;
        in attribute boilingThreshold : CelsiusTemperatureValue;

        entry; then off;
        state off;
        state heating;
        state keepWarm;

        transition switchOn first off accept SwitchOn then heating;
        transition boiled first heating if temperature >= boilingThreshold then off;
        transition dryWhileHeating first heating accept DryHeatingDetected then off;
        transition selectKeepWarm first off accept KeepWarmSelected then keepWarm;
        transition dryWhileWarm first keepWarm accept DryHeatingDetected then off;
    }

    calc def BoilingTime {
        doc /* 沸騰までの時間 = 水の質量 × 比熱 × 温度差 ÷ (ヒーター出力 × 効率) */
        in waterVolume : VolumeValue;
        in temperatureRise : TemperatureDifferenceValue;
        in heaterPower : PowerValue;
        in efficiency : Real;
        attribute waterDensity : MassDensityValue = 1000 [kg/m^3];
        attribute specificHeat : SpecificHeatCapacityValue = 4186 [J/(kg*K)];
        return : DurationValue = waterDensity * waterVolume * specificHeat * temperatureRise / (heaterPower * efficiency);
    }

    requirement def BoilingTimeRequirement {
        doc /* 指定した量の水を制限時間以内に沸かす。初期水温は 20 °C (温度差 80 K) と仮定する。 */
        subject kettle : Kettle;
        attribute waterVolume : VolumeValue;
        attribute temperatureRise : TemperatureDifferenceValue;
        attribute timeLimit : DurationValue;
        require constraint { waterVolume <= kettle.body.capacity }
        require constraint { BoilingTime(waterVolume, temperatureRise, kettle.heater.ratedPower, kettle.efficiency) <= timeLimit }
    }

    requirement <'R-001'> boilOneLitre : BoilingTimeRequirement {
        doc /* 1 L の水を 5 分以内に沸かす。 */
        subject kettle : Kettle;
        attribute :>> waterVolume = 1 [L];
        attribute :>> temperatureRise = 80 [K];
        attribute :>> timeLimit = 5 [min];
    }

    satisfy boilOneLitre by kettleSystem.kettle;
}
