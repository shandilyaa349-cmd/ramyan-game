// Ramayana — The Divine Journey
// RamayanaSaveGame.cpp — Deterministic CRC32 checksum computation.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Save/RamayanaSaveGame.h"
#include "Misc/Crc.h"
#include "Misc/StringBuilder.h"

uint32 URamayanaSaveGame::ComputeChecksum() const
{
    TStringBuilder<1024> Builder;
    Builder.Appendf(TEXT("V%d|CP:%s|H:%.2f|S:%.2f|Loc:%.2f,%.2f,%.2f|G:%d|L:%s|"),
        SchemaVersion,
        *ActiveCheckpointTag.ToString(),
        PlayerHealth,
        PlayerStamina,
        PlayerTransform.GetLocation().X,
        PlayerTransform.GetLocation().Y,
        PlayerTransform.GetLocation().Z,
        static_cast<int32>(UserSettings.GraphicsTier),
        *UserSettings.LanguageCode);

    // Deterministic sorting of quests and individual objective key=value pairs prevents equal-sum tampering
    TArray<FString> QuestTokens;
    QuestTokens.Reserve(QuestProgress.Num());
    for (const FQuestRuntimeProgress& QP : QuestProgress)
    {
        TArray<FString> ObjTokens;
        ObjTokens.Reserve(QP.ObjectiveCounts.Num());
        for (const TPair<FName, int32>& Pair : QP.ObjectiveCounts)
        {
            ObjTokens.Add(FString::Printf(TEXT("%s=%d"), *Pair.Key.ToString(), Pair.Value));
        }
        ObjTokens.Sort();
        QuestTokens.Add(FString::Printf(TEXT("%s:%d:[%s]"), *QP.QuestId.ToString(), static_cast<int32>(QP.State), *FString::Join(ObjTokens, TEXT("&"))));
    }
    QuestTokens.Sort();
    for (const FString& Tok : QuestTokens)
    {
        Builder.Append(Tok);
        Builder.AppendChar(TEXT(';'));
    }

    TArray<FString> InvTokens;
    InvTokens.Reserve(InventorySlots.Num());
    for (const FRamayanaInventorySlot& Slot : InventorySlots)
    {
        InvTokens.Add(FString::Printf(TEXT("%s:%d:%d"), *Slot.ItemId.ToString(), Slot.Quantity, Slot.bEquipped ? 1 : 0));
    }
    InvTokens.Sort();
    for (const FString& Tok : InvTokens)
    {
        Builder.Append(Tok);
        Builder.AppendChar(TEXT(','));
    }

    return FCrc::StrCrc32(Builder.ToString());
}

void URamayanaSaveGame::RefreshChecksum()
{
    PayloadChecksum = ComputeChecksum();
}

bool URamayanaSaveGame::VerifyChecksum() const
{
    return PayloadChecksum != 0 && PayloadChecksum == ComputeChecksum();
}
