// Ramayana — The Divine Journey
// InventoryTypes.h — Stable ID-based inventory item definitions.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "InventoryTypes.generated.h"

UENUM(BlueprintType)
enum class ERamayanaItemCategory : uint8
{
    Weapon      UMETA(DisplayName = "Weapon"),
    QuestItem   UMETA(DisplayName = "Quest Item"),
    Consumable  UMETA(DisplayName = "Consumable"),
    Equipment   UMETA(DisplayName = "Equipment"),
    LoreScroll  UMETA(DisplayName = "Lore Scroll")
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FRamayanaItemDefinition : public FTableRowBase
{
    GENERATED_BODY()

    /** Stable ID independent of localization (e.g., ITEM_KODANDA_BOW). */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    FName ItemId = NAME_None;

    /** Key resolved via ULocalizationSubsystem. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    FName DisplayNameKey = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    FName DescriptionKey = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    ERamayanaItemCategory Category = ERamayanaItemCategory::Consumable;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    int32 MaxStackSize = 99;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    bool bIsKeyItem = false;

    /** Optional heal amount when consumed (for consumables like herb balm). */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Item")
    float HealAmount = 0.0f;
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FRamayanaInventorySlot
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Inventory")
    FName ItemId = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Inventory")
    int32 Quantity = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Inventory")
    bool bEquipped = false;
};
