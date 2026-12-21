package CrossingRequirements {
    public import ScalarValues::*;
    public import CrossingStructure::*;

    requirement def ArrivalClearanceRequirement {
        subject crossing : CrossingSystem;
        require constraint {
            crossing.guaranteedArrivalLeadTime >= 30 [s]
        }
    }

    requirement def WarningSoundRequirement {
        subject crossing : CrossingSystem;
        require constraint {
            crossing.warningSound.soundLevel >= 70 [dB]
        }
    }

    requirement def BackupPowerRequirement {
        subject crossing : CrossingSystem;
        require constraint {
            crossing.battery.capacity >= 40 [Ah]
        }
    }

    requirement def DetectionDistanceRequirement {
        subject crossing : CrossingSystem;
        require constraint {
            crossing.approachDetector.detectionDistance
                >= crossing.requiredDetectionDistance
        }
    }

    verification def VerifyWarningSound {
        subject crossing : CrossingSystem;
        objective warningSoundRequirement : WarningSoundRequirement;
    }

    part def RequirementsCompliantCrossing :> CrossingSystem {
        satisfy arrivalClearance : ArrivalClearanceRequirement;
        satisfy warningSound : WarningSoundRequirement;
        satisfy backupPower : BackupPowerRequirement;
        satisfy detectionDistance : DetectionDistanceRequirement;

        verification warningSoundCheck : VerifyWarningSound;
    }
}
