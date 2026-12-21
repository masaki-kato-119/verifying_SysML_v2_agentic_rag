package WindTurbineRequirements {
    private import ScalarValues::*;
    private import WindTurbineDefinitions::*;
    private import WindTurbineStructure::*;

    requirement def FeatheringRequirement {
        doc /* 風速がカットアウト風速 25 m/s を超えたとき、10 s 以内にフェザリングを完了する。 */
        attribute cutOutWindSpeed : Real;
        attribute featheringTime : Real;
        require constraint {
            featheringTime <= 10.0
        }
    }

    requirement def OutputRegulationRequirement {
        doc /* 出力を定格出力の ±5 % に保つ。 */
        attribute ratedPower : Real;
        attribute actualPower : Real;
        require constraint {
            actualPower >= 0.95 * ratedPower and actualPower <= 1.05 * ratedPower
        }
    }

    requirement def PitchRateRequirement {
        doc /* ピッチ角速度は 10 deg/s 以下とする。 */
        attribute pitchRate : Real;
        require constraint {
            pitchRate <= 10.0
        }
    }

    requirement feathering : FeatheringRequirement {
        <'REQ-WT-001'>
        attribute :>> featheringTime = 8.0;
    }
    requirement outputRegulation : OutputRegulationRequirement {
        <'REQ-WT-002'>
    }
    requirement pitchRate : PitchRateRequirement {
        <'REQ-WT-003'>
        attribute :>> pitchRate = 8.0;
    }

    satisfy feathering by windFarm.turbine;
    satisfy outputRegulation by windFarm.turbine;
    satisfy pitchRate by windFarm.turbine.pitchDrive;

    // 検証
    verification def PitchRateTest {
        doc /* ピッチ駆動装置の最大角速度を試験で確認する。 */
        subject testTarget : PitchDrive;
        objective {
            verify pitchRate;
        }
    }

    part pitchRateTestRun {
        verification pitchRateVerification : PitchRateTest;
    }
}
