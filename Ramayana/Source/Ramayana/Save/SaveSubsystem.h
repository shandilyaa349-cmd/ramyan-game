// Ramayana — The Divine Journey
// SaveSubsystem.h — Offline-only save/load subsystem with backup slot corruption recovery.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Save/RamayanaSaveGame.h"
#include "SaveSubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnSaveLoaded, bool, bSuccess, bool, bRecoveredFromBackup);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnSaveWritten, bool, bSuccess);

UCLASS()
class RAMAYANA_API USaveSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    static constexpr const TCHAR* PrimarySlot = TEXT("Ramayana_Slot0_Primary");
    static constexpr const TCHAR* BackupSlot  = TEXT("Ramayana_Slot0_Backup");

    virtual void Initialize(FSubsystemCollectionBase& Collection) override;

    UFUNCTION(BlueprintCallable, Category = "Save")
    bool SaveCurrentState(const FTransform& PlayerTransform, FName CheckpointTag, float Health, float Stamina);

    UFUNCTION(BlueprintCallable, Category = "Save")
    bool LoadWithRecovery(bool& bOutRecoveredFromBackup);

    UFUNCTION(BlueprintCallable, Category = "Save")
    void ApplyGraphicsTier(ERamayanaGraphicsTier Tier);

    UFUNCTION(BlueprintPure, Category = "Save")
    URamayanaSaveGame* GetActiveSave() const { return ActiveSave; }

    UFUNCTION(BlueprintPure, Category = "Save")
    const FRamayanaUserSettings& GetUserSettings() const;

    UFUNCTION(BlueprintCallable, Category = "Save")
    void UpdateUserSettings(const FRamayanaUserSettings& NewSettings, bool bPersistImmediately = true);

    UFUNCTION(BlueprintCallable, Category = "Save")
    bool DeleteSaveSlots();

    UPROPERTY(BlueprintAssignable, Category = "Save|Events")
    FOnSaveLoaded OnSaveLoaded;

    UPROPERTY(BlueprintAssignable, Category = "Save|Events")
    FOnSaveWritten OnSaveWritten;

protected:
    UPROPERTY()
    TObjectPtr<URamayanaSaveGame> ActiveSave;

    bool TryLoadValidatedSlot(const FString& SlotName, URamayanaSaveGame*& OutSave) const;
    bool MigrateIfNeeded(URamayanaSaveGame* SaveObj) const;
    bool WriteSlotWithChecksum(URamayanaSaveGame* SaveObj, const FString& SlotName) const;
};
