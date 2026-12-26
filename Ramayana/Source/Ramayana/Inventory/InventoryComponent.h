// Ramayana — The Divine Journey
// InventoryComponent.h — Manages weapons, quest items, consumables, equipment, and lore scrolls.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Inventory/InventoryTypes.h"
#include "InventoryComponent.generated.h"

class UDataTable;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnInventoryUpdated, FName, ItemId, int32, NewQuantity);

UCLASS(ClassGroup = (Ramayana), meta = (BlueprintSpawnableComponent))
class RAMAYANA_API UInventoryComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UInventoryComponent();

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool AddItem(FName ItemId, int32 Quantity = 1);

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool ConsumeItem(FName ItemId, int32 Quantity = 1);

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool UseConsumableOnOwner(FName ItemId);

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool EquipItem(FName ItemId);

    UFUNCTION(BlueprintPure, Category = "Inventory")
    int32 GetItemQuantity(FName ItemId) const;

    UFUNCTION(BlueprintPure, Category = "Inventory")
    bool HasItem(FName ItemId, int32 MinQuantity = 1) const;

    UFUNCTION(BlueprintPure, Category = "Inventory")
    const TArray<FRamayanaInventorySlot>& GetAllSlots() const { return Slots; }

    UFUNCTION(BlueprintCallable, Category = "Inventory|Save")
    void RestoreFromSave(const TArray<FRamayanaInventorySlot>& SavedSlots);

    UPROPERTY(BlueprintAssignable, Category = "Inventory|Events")
    FOnInventoryUpdated OnInventoryUpdated;

protected:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Inventory")
    TObjectPtr<UDataTable> ItemCatalogTable;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Inventory")
    TArray<FRamayanaInventorySlot> Slots;

    const FRamayanaItemDefinition* FindDefinition(FName ItemId) const;
};
