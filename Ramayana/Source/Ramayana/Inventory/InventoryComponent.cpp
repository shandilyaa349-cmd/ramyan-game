// Ramayana — The Divine Journey
// InventoryComponent.cpp — Stable-ID inventory implementation.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Inventory/InventoryComponent.h"
#include "Characters/RamayanaCharacterBase.h"
#include "Engine/DataTable.h"
#include "Ramayana.h"

UInventoryComponent::UInventoryComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}

const FRamayanaItemDefinition* UInventoryComponent::FindDefinition(FName ItemId) const
{
    if (!ItemCatalogTable || ItemId.IsNone())
    {
        return nullptr;
    }
    return ItemCatalogTable->FindRow<FRamayanaItemDefinition>(ItemId, TEXT("InventoryLookup"));
}

bool UInventoryComponent::AddItem(FName ItemId, int32 Quantity)
{
    if (ItemId.IsNone() || Quantity <= 0)
    {
        return false;
    }

    int32 MaxStack = 99;
    if (const FRamayanaItemDefinition* Def = FindDefinition(ItemId))
    {
        MaxStack = FMath::Max(1, Def->MaxStackSize);
    }

    for (FRamayanaInventorySlot& Slot : Slots)
    {
        if (Slot.ItemId == ItemId)
        {
            Slot.Quantity = FMath::Clamp(Slot.Quantity + Quantity, 0, MaxStack);
            OnInventoryUpdated.Broadcast(ItemId, Slot.Quantity);
            return true;
        }
    }

    FRamayanaInventorySlot NewSlot;
    NewSlot.ItemId = ItemId;
    NewSlot.Quantity = FMath::Clamp(Quantity, 0, MaxStack);
    Slots.Add(NewSlot);
    OnInventoryUpdated.Broadcast(ItemId, NewSlot.Quantity);
    return true;
}

bool UInventoryComponent::ConsumeItem(FName ItemId, int32 Quantity)
{
    if (ItemId.IsNone() || Quantity <= 0)
    {
        return false;
    }

    for (int32 i = 0; i < Slots.Num(); ++i)
    {
        if (Slots[i].ItemId == ItemId)
        {
            if (Slots[i].Quantity < Quantity)
            {
                return false;
            }
            Slots[i].Quantity -= Quantity;
            const int32 Remaining = Slots[i].Quantity;
            if (Remaining <= 0)
            {
                Slots.RemoveAt(i);
            }
            OnInventoryUpdated.Broadcast(ItemId, Remaining);
            return true;
        }
    }
    return false;
}

bool UInventoryComponent::UseConsumableOnOwner(FName ItemId)
{
    if (!HasItem(ItemId, 1))
    {
        return false;
    }

    float HealAmount = 35.0f; // Safe fallback for ITEM_HERB_BALM if DataTable not yet bound
    if (const FRamayanaItemDefinition* Def = FindDefinition(ItemId))
    {
        if (Def->Category != ERamayanaItemCategory::Consumable)
        {
            return false;
        }
        HealAmount = Def->HealAmount;
    }
    else if (ItemId != TEXT("ITEM_HERB_BALM"))
    {
        return false;
    }

    if (ARamayanaCharacterBase* OwnerChar = Cast<ARamayanaCharacterBase>(GetOwner()))
    {
        if (OwnerChar->GetCurrentHealth() >= OwnerChar->GetMaxHealth())
        {
            return false;
        }
        if (ConsumeItem(ItemId, 1))
        {
            OwnerChar->RestoreHealth(HealAmount);
            return true;
        }
    }
    return false;
}

bool UInventoryComponent::EquipItem(FName ItemId)
{
    bool bFound = false;
    for (FRamayanaInventorySlot& Slot : Slots)
    {
        if (Slot.ItemId == ItemId && Slot.Quantity > 0)
        {
            Slot.bEquipped = true;
            bFound = true;
        }
    }
    return bFound;
}

int32 UInventoryComponent::GetItemQuantity(FName ItemId) const
{
    for (const FRamayanaInventorySlot& Slot : Slots)
    {
        if (Slot.ItemId == ItemId)
        {
            return Slot.Quantity;
        }
    }
    return 0;
}

bool UInventoryComponent::HasItem(FName ItemId, int32 MinQuantity) const
{
    return GetItemQuantity(ItemId) >= MinQuantity;
}

void UInventoryComponent::RestoreFromSave(const TArray<FRamayanaInventorySlot>& SavedSlots)
{
    Slots = SavedSlots;
    for (const FRamayanaInventorySlot& Slot : Slots)
    {
        OnInventoryUpdated.Broadcast(Slot.ItemId, Slot.Quantity);
    }
}
