// Ramayana — The Divine Journey
// SaveSubsystem.cpp — Offline save/load with CRC32 validation, backup fallback, and schema migration.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Save/SaveSubsystem.h"
#include "Quests/QuestSubsystem.h"
#include "Inventory/InventoryComponent.h"
#include "Characters/RamaPlayerCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/GameInstance.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Ramayana.h"

void USaveSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);

    ActiveSave = Cast<URamayanaSaveGame>(UGameplayStatics::CreateSaveGameObject(URamayanaSaveGame::StaticClass()));
    if (ActiveSave)
    {
        ActiveSave->RefreshChecksum();
    }
}

bool USaveSubsystem::SaveCurrentState(const FTransform& PlayerTransform, FName CheckpointTag, float Health, float Stamina)
{
    if (!ActiveSave)
    {
        ActiveSave = Cast<URamayanaSaveGame>(UGameplayStatics::CreateSaveGameObject(URamayanaSaveGame::StaticClass()));
    }
    if (!ActiveSave)
    {
        OnSaveWritten.Broadcast(false);
        return false;
    }

    // Rotate previous valid primary slot into backup before overwriting
    URamayanaSaveGame* ExistingPrimary = nullptr;
    if (TryLoadValidatedSlot(PrimarySlot, ExistingPrimary))
    {
        WriteSlotWithChecksum(ExistingPrimary, BackupSlot);
    }

    ActiveSave->SchemaVersion = URamayanaSaveGame::CurrentSchemaVersion;
    ActiveSave->PlayerTransform = PlayerTransform;
    ActiveSave->ActiveCheckpointTag = CheckpointTag;
    ActiveSave->PlayerHealth = Health;
    ActiveSave->PlayerStamina = Stamina;

    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            ActiveSave->QuestProgress = QuestSys->ExportProgressForSave();
        }
        if (APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(GI, 0))
        {
            if (UInventoryComponent* InvComp = PlayerPawn->FindComponentByClass<UInventoryComponent>())
            {
                ActiveSave->InventorySlots = InvComp->GetAllSlots();
            }
        }
    }

    const bool bOk = WriteSlotWithChecksum(ActiveSave, PrimarySlot);
    if (bOk)
    {
        // Keep backup in sync on explicit clean save if backup does not exist yet
        if (!UGameplayStatics::DoesSaveGameExist(BackupSlot, 0))
        {
            WriteSlotWithChecksum(ActiveSave, BackupSlot);
        }
        UE_LOG(LogRamayanaSave, Log, TEXT("Saved offline slot '%s' at checkpoint %s"), PrimarySlot, *CheckpointTag.ToString());
    }
    else
    {
        UE_LOG(LogRamayanaSave, Error, TEXT("Failed writing offline save slot '%s'"), PrimarySlot);
    }

    OnSaveWritten.Broadcast(bOk);
    return bOk;
}

bool USaveSubsystem::LoadWithRecovery(bool& bOutRecoveredFromBackup)
{
    bOutRecoveredFromBackup = false;

    URamayanaSaveGame* Loaded = nullptr;
    if (TryLoadValidatedSlot(PrimarySlot, Loaded))
    {
        ActiveSave = Loaded;
    }
    else if (TryLoadValidatedSlot(BackupSlot, Loaded))
    {
        UE_LOG(LogRamayanaSave, Warning, TEXT("Primary save missing or corrupted; recovered from backup slot '%s'."), BackupSlot);
        ActiveSave = Loaded;
        bOutRecoveredFromBackup = true;
        WriteSlotWithChecksum(ActiveSave, PrimarySlot);
    }
    else
    {
        UE_LOG(LogRamayanaSave, Warning, TEXT("No valid save found; initializing fresh default save state."));
        ActiveSave = Cast<URamayanaSaveGame>(UGameplayStatics::CreateSaveGameObject(URamayanaSaveGame::StaticClass()));
        if (ActiveSave)
        {
            ActiveSave->RefreshChecksum();
        }
        OnSaveLoaded.Broadcast(false, false);
        return false;
    }

    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->RestoreProgressFromSave(ActiveSave->QuestProgress);
        }
        if (ARamaPlayerCharacter* Rama = Cast<ARamaPlayerCharacter>(UGameplayStatics::GetPlayerPawn(GI, 0)))
        {
            if (UInventoryComponent* InvComp = Rama->GetInventoryComponent())
            {
                InvComp->RestoreFromSave(ActiveSave->InventorySlots);
            }
            if (!ActiveSave->PlayerTransform.ContainsNaN())
            {
                Rama->SetActorTransform(ActiveSave->PlayerTransform, false, nullptr, ETeleportType::ResetPhysics);
            }
            Rama->ApplySavedVitals(ActiveSave->PlayerHealth, ActiveSave->PlayerStamina);
            Rama->SetLookSensitivity(ActiveSave->UserSettings.LookSensitivity);
            Rama->SetReducedMotion(ActiveSave->UserSettings.bReducedMotion);
        }
    }

    ApplyGraphicsTier(ActiveSave->UserSettings.GraphicsTier);
    OnSaveLoaded.Broadcast(true, bOutRecoveredFromBackup);
    return true;
}

bool USaveSubsystem::TryLoadValidatedSlot(const FString& SlotName, URamayanaSaveGame*& OutSave) const
{
    OutSave = nullptr;
    if (!UGameplayStatics::DoesSaveGameExist(SlotName, 0))
    {
        return false;
    }

    URamayanaSaveGame* Candidate = Cast<URamayanaSaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName, 0));
    if (!Candidate)
    {
        UE_LOG(LogRamayanaSave, Warning, TEXT("Save slot '%s' could not be deserialized."), *SlotName);
        return false;
    }

    if (!MigrateIfNeeded(Candidate))
    {
        UE_LOG(LogRamayanaSave, Warning, TEXT("Save slot '%s' schema migration failed (v%d)."), *SlotName, Candidate->SchemaVersion);
        return false;
    }

    if (!Candidate->VerifyChecksum())
    {
        UE_LOG(LogRamayanaSave, Warning, TEXT("Save slot '%s' checksum mismatch (corruption detected)."), *SlotName);
        return false;
    }

    OutSave = Candidate;
    return true;
}

bool USaveSubsystem::MigrateIfNeeded(URamayanaSaveGame* SaveObj) const
{
    if (!SaveObj)
    {
        return false;
    }
    if (SaveObj->SchemaVersion <= 0 || SaveObj->SchemaVersion > URamayanaSaveGame::CurrentSchemaVersion)
    {
        return false;
    }
    // Future migrations go here (e.g., v1 -> v2 field upgrades)
    SaveObj->SchemaVersion = URamayanaSaveGame::CurrentSchemaVersion;
    return true;
}

bool USaveSubsystem::WriteSlotWithChecksum(URamayanaSaveGame* SaveObj, const FString& SlotName) const
{
    if (!SaveObj)
    {
        return false;
    }
    SaveObj->SaveSlotName = SlotName;
    SaveObj->RefreshChecksum();
    return UGameplayStatics::SaveGameToSlot(SaveObj, SlotName, 0);
}

void USaveSubsystem::ApplyGraphicsTier(ERamayanaGraphicsTier Tier)
{
    int32 QualityLevel = 1;
    int32 ScreenPct = 75;
    int32 MaxFPS = 30;

    switch (Tier)
    {
    case ERamayanaGraphicsTier::Low:
        QualityLevel = 0;
        ScreenPct = 55;
        MaxFPS = 30;
        break;
    case ERamayanaGraphicsTier::Medium:
        QualityLevel = 1;
        ScreenPct = 75;
        MaxFPS = 30;
        break;
    case ERamayanaGraphicsTier::High:
        QualityLevel = 2;
        ScreenPct = 92;
        MaxFPS = 60;
        break;
    }

    if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
    {
        Settings->SetOverallScalabilityLevel(QualityLevel);
        Settings->SetFrameRateLimit(static_cast<float>(MaxFPS));
        Settings->ApplySettings(false);
    }

    if (IConsoleVariable* ResVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
    {
        ResVar->Set(ScreenPct, ECVF_SetByGameSetting);
    }
    if (IConsoleVariable* FpsVar = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")))
    {
        FpsVar->Set(MaxFPS, ECVF_SetByGameSetting);
    }

    if (ActiveSave)
    {
        ActiveSave->UserSettings.GraphicsTier = Tier;
    }
}

const FRamayanaUserSettings& USaveSubsystem::GetUserSettings() const
{
    static const FRamayanaUserSettings DefaultSettings;
    return ActiveSave ? ActiveSave->UserSettings : DefaultSettings;
}

void USaveSubsystem::UpdateUserSettings(const FRamayanaUserSettings& NewSettings, bool bPersistImmediately)
{
    if (!ActiveSave)
    {
        ActiveSave = Cast<URamayanaSaveGame>(UGameplayStatics::CreateSaveGameObject(URamayanaSaveGame::StaticClass()));
    }
    if (!ActiveSave)
    {
        return;
    }

    ActiveSave->UserSettings = NewSettings;
    ApplyGraphicsTier(NewSettings.GraphicsTier);

    if (UGameInstance* GI = GetGameInstance())
    {
        if (ARamaPlayerCharacter* Rama = Cast<ARamaPlayerCharacter>(UGameplayStatics::GetPlayerPawn(GI, 0)))
        {
            Rama->SetLookSensitivity(NewSettings.LookSensitivity);
            Rama->SetReducedMotion(NewSettings.bReducedMotion);
        }
    }

    if (bPersistImmediately)
    {
        WriteSlotWithChecksum(ActiveSave, PrimarySlot);
    }
}

bool USaveSubsystem::DeleteSaveSlots()
{
    bool bRemoved = false;
    if (UGameplayStatics::DoesSaveGameExist(PrimarySlot, 0))
    {
        bRemoved |= UGameplayStatics::DeleteGameInSlot(PrimarySlot, 0);
    }
    if (UGameplayStatics::DoesSaveGameExist(BackupSlot, 0))
    {
        bRemoved |= UGameplayStatics::DeleteGameInSlot(BackupSlot, 0);
    }
    ActiveSave = Cast<URamayanaSaveGame>(UGameplayStatics::CreateSaveGameObject(URamayanaSaveGame::StaticClass()));
    return bRemoved;
}
