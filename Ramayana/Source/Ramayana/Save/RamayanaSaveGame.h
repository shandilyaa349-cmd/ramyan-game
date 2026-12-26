// Ramayana — The Divine Journey
// RamayanaSaveGame.h — Offline-only save schema with versioning & checksum integrity.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Inventory/InventoryTypes.h"
#include "Quests/QuestTypes.h"
#include "RamayanaSaveGame.generated.h"

UENUM(BlueprintType)
enum class ERamayanaGraphicsTier : uint8
{
    Low    UMETA(DisplayName = "LOW (30 FPS / 55% Scale)"),
    Medium UMETA(DisplayName = "MEDIUM (30 FPS / 75% Scale)"),
    High   UMETA(DisplayName = "HIGH (60 FPS / 92% Scale)")
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FRamayanaTouchControlLayout
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings|Touch")
    float GlobalButtonScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings|Touch")
    TMap<FName, FVector2D> ButtonOffsets;
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FRamayanaUserSettings
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    ERamayanaGraphicsTier GraphicsTier = ERamayanaGraphicsTier::Medium;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    float LookSensitivity = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    float MasterVolume = 0.85f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    float MusicVolume = 0.75f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    float SFXVolume = 0.90f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    float TextSizeScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    bool bReducedMotion = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    FString LanguageCode = TEXT("en");

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settings")
    FRamayanaTouchControlLayout TouchLayout;
};

UCLASS()
class RAMAYANA_API URamayanaSaveGame : public USaveGame
{
    GENERATED_BODY()

public:
    static constexpr int32 CurrentSchemaVersion = 1;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Meta")
    int32 SchemaVersion = CurrentSchemaVersion;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Meta")
    uint32 PayloadChecksum = 0;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Meta")
    FString SaveSlotName = TEXT("Ramayana_Primary");

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Player")
    FTransform PlayerTransform = FTransform::Identity;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Player")
    FName ActiveCheckpointTag = TEXT("CP_PANCHAVATI_START");

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Player")
    float PlayerHealth = 120.0f;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Player")
    float PlayerStamina = 100.0f;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|World")
    TArray<FQuestRuntimeProgress> QuestProgress;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|World")
    TArray<FRamayanaInventorySlot> InventorySlots;

    UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Save|Settings")
    FRamayanaUserSettings UserSettings;

    /** Computes deterministic CRC32 checksum over serialized gameplay fields for corruption detection. */
    uint32 ComputeChecksum() const;

    /** Updates PayloadChecksum to match current data. */
    void RefreshChecksum();

    /** Returns true if PayloadChecksum matches current data. */
    bool VerifyChecksum() const;
};
