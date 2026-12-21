package PumpBehavior {
    private import ScalarValues::*;
    private import PumpDefinitions::*;

    action def Infuse {
        in attribute requestedRate_mL_per_h : Real;
        in attribute targetVolume_mL : Real;
        out attribute recordedVolume_mL : Real;
        out attribute recordedRate_mL_per_h : Real;

        action receiveSettings {
            out attribute rate_mL_per_h : Real;
            out attribute volume_mL : Real;
        }

        action calculateFlow {
            in attribute rate_mL_per_h : Real;
            out attribute motorSpeedCommand : Real;
        }

        action drivePump {
            in attribute motorSpeedCommand : Real;
            out attribute deliveredVolume_mL : Real;
        }

        action recordDose {
            in attribute deliveredVolume_mL : Real;
            in attribute rate_mL_per_h : Real;
            out attribute recordedVolume_mL : Real;
            out attribute recordedRate_mL_per_h : Real;
        }

        first receiveSettings;
        then calculateFlow;
        then drivePump;
        then recordDose;

        flow of Real from requestedRate_mL_per_h to receiveSettings.rate_mL_per_h;
        flow of Real from targetVolume_mL to receiveSettings.volume_mL;
        flow of Real from receiveSettings.rate_mL_per_h to calculateFlow.rate_mL_per_h;
        flow of Real from calculateFlow.motorSpeedCommand to drivePump.motorSpeedCommand;
        flow of Real from drivePump.deliveredVolume_mL to recordDose.deliveredVolume_mL;
        flow of Real from receiveSettings.rate_mL_per_h to recordDose.rate_mL_per_h;
        flow of Real from recordDose.recordedVolume_mL to recordedVolume_mL;
        flow of Real from recordDose.recordedRate_mL_per_h to recordedRate_mL_per_h;
    }

    calc def CompletionTime {
        in attribute totalVolume_mL : Real;
        in attribute flowRate_mL_per_h : Real;
        out attribute completionTime_h : Real;

        attribute calculation : Real = totalVolume_mL / flowRate_mL_per_h;
    }
}
