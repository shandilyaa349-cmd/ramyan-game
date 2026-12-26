// Ramayana — The Divine Journey
// QuestSubsystem.cpp — Quest state transitions, Panchavati vertical slice defaults, and save export/import.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Quests/QuestSubsystem.h"
#include "Engine/DataTable.h"
#include "Ramayana.h"

void UQuestSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    RegisterDefaultPanchavatiQuests();
}

void UQuestSubsystem::LoadQuestTable(UDataTable* InQuestTable)
{
    if (!InQuestTable)
    {
        return;
    }

    TArray<FQuestDefinitionRow*> Rows;
    InQuestTable->GetAllRows(TEXT("QuestSubsystemLoad"), Rows);
    for (const FQuestDefinitionRow* Row : Rows)
    {
        if (Row && !Row->QuestId.IsNone())
        {
            Definitions.Add(Row->QuestId, *Row);
            if (!ProgressMap.Contains(Row->QuestId))
            {
                FQuestRuntimeProgress Progress;
                Progress.QuestId = Row->QuestId;
                Progress.State = Row->PrerequisiteQuestId.IsNone() ? EQuestState::Available : EQuestState::Unavailable;
                ProgressMap.Add(Row->QuestId, Progress);
            }
        }
    }
    RefreshAvailability();
}

void UQuestSubsystem::RegisterDefaultPanchavatiQuests()
{
    if (Definitions.Num() > 0)
    {
        return;
    }

    // Main Quest — Traditional Panchavati hermitage & forest defence framing
    {
        FQuestDefinitionRow Main;
        Main.QuestId = TEXT("Q_PANCHAVATI_MAIN");
        Main.TitleLocKey = TEXT("quest.main.title");
        Main.SummaryLocKey = TEXT("quest.main.desc");
        Main.bIsMainQuest = true;
        Main.bIsOriginalSideFiction = false;
        Main.CheckpointTagOnStart = TEXT("CP_PANCHAVATI_START");
        Main.CheckpointTagOnComplete = TEXT("CP_PANCHAVATI_COMPLETE");

        FQuestObjectiveDefinition Obj1;
        Obj1.ObjectiveId = TEXT("OBJ_REACH_HERMITAGE");
        Obj1.DescriptionLocKey = TEXT("quest.main.obj_01_follow_path");
        Obj1.RequiredCount = 1;
        Main.Objectives.Add(Obj1);

        FQuestObjectiveDefinition Obj2;
        Obj2.ObjectiveId = TEXT("OBJ_SPEAK_LAKSHMANA");
        Obj2.DescriptionLocKey = TEXT("quest.main.obj_02_speak_lakshmana");
        Obj2.RequiredCount = 1;
        Main.Objectives.Add(Obj2);

        FQuestObjectiveDefinition Obj3;
        Obj3.ObjectiveId = TEXT("OBJ_INSPECT_MARKER");
        Obj3.DescriptionLocKey = TEXT("quest.main.obj_03_inspect_marker");
        Obj3.RequiredCount = 1;
        Main.Objectives.Add(Obj3);

        FQuestObjectiveDefinition Obj4;
        Obj4.ObjectiveId = TEXT("OBJ_CLEAR_SCOUTS");
        Obj4.DescriptionLocKey = TEXT("quest.main.obj_04_defeat_raiders");
        Obj4.RequiredCount = 3;
        Main.Objectives.Add(Obj4);

        FQuestObjectiveDefinition Obj5;
        Obj5.ObjectiveId = TEXT("OBJ_ACTIVATE_ALTAR");
        Obj5.DescriptionLocKey = TEXT("quest.main.obj_05_restore_altar");
        Obj5.RequiredCount = 1;
        Main.Objectives.Add(Obj5);

        Definitions.Add(Main.QuestId, Main);
        FQuestRuntimeProgress P;
        P.QuestId = Main.QuestId;
        P.State = EQuestState::Available;
        ProgressMap.Add(Main.QuestId, P);
    }

    // Optional Exploration Side Quest — Clearly marked as original invented fiction
    {
        FQuestDefinitionRow Side;
        Side.QuestId = TEXT("Q_PANCHAVATI_SHRINE");
        Side.TitleLocKey = TEXT("quest.side.title");
        Side.SummaryLocKey = TEXT("quest.side.desc");
        Side.bIsMainQuest = false;
        Side.bIsOriginalSideFiction = true;
        Side.CheckpointTagOnComplete = TEXT("CP_PANCHAVATI_SHRINE");

        FQuestObjectiveDefinition Obj1;
        Obj1.ObjectiveId = TEXT("OBJ_GATHER_OIL");
        Obj1.DescriptionLocKey = TEXT("quest.side.obj_01_gather_oil");
        Obj1.RequiredCount = 1;
        Obj1.bOptional = true;
        Side.Objectives.Add(Obj1);

        FQuestObjectiveDefinition Obj2;
        Obj2.ObjectiveId = TEXT("OBJ_PICK_LOTUS");
        Obj2.DescriptionLocKey = TEXT("quest.side.obj_02_pick_lotus");
        Obj2.RequiredCount = 1;
        Obj2.bOptional = true;
        Side.Objectives.Add(Obj2);

        FQuestObjectiveDefinition Obj3;
        Obj3.ObjectiveId = TEXT("OBJ_LIGHT_DIYAS");
        Obj3.DescriptionLocKey = TEXT("quest.side.obj_03_light_diyas");
        Obj3.RequiredCount = 3;
        Obj3.bOptional = true;
        Side.Objectives.Add(Obj3);

        FQuestObjectiveDefinition Obj4;
        Obj4.ObjectiveId = TEXT("OBJ_OFFER_PRAYER");
        Obj4.DescriptionLocKey = TEXT("quest.side.obj_04_offer_prayer");
        Obj4.RequiredCount = 1;
        Obj4.bOptional = true;
        Side.Objectives.Add(Obj4);

        Definitions.Add(Side.QuestId, Side);
        FQuestRuntimeProgress P;
        P.QuestId = Side.QuestId;
        P.State = EQuestState::Available;
        ProgressMap.Add(Side.QuestId, P);
    }
}

bool UQuestSubsystem::StartQuest(FName QuestId)
{
    FQuestRuntimeProgress* Progress = ProgressMap.Find(QuestId);
    const FQuestDefinitionRow* Def = Definitions.Find(QuestId);
    if (!Progress || !Def)
    {
        return false;
    }
    if (Progress->State != EQuestState::Available)
    {
        return false;
    }

    SetStateInternal(QuestId, EQuestState::Active);
    if (!Def->CheckpointTagOnStart.IsNone())
    {
        OnCheckpointTriggered.Broadcast(Def->CheckpointTagOnStart);
    }
    return true;
}

bool UQuestSubsystem::AdvanceObjective(FName QuestId, FName ObjectiveId, int32 Delta)
{
    if (Delta <= 0)
    {
        return false;
    }
    FQuestRuntimeProgress* Progress = ProgressMap.Find(QuestId);
    const FQuestDefinitionRow* Def = Definitions.Find(QuestId);
    if (!Progress || !Def || Progress->State != EQuestState::Active)
    {
        return false;
    }

    const FQuestObjectiveDefinition* TargetObj = nullptr;
    for (const FQuestObjectiveDefinition& Obj : Def->Objectives)
    {
        if (Obj.ObjectiveId == ObjectiveId)
        {
            TargetObj = &Obj;
            break;
        }
    }
    if (!TargetObj)
    {
        return false;
    }

    int32& Count = Progress->ObjectiveCounts.FindOrAdd(ObjectiveId);
    Count = FMath::Clamp(Count + Delta, 0, TargetObj->RequiredCount);
    OnQuestObjectiveUpdated.Broadcast(QuestId, ObjectiveId, Count);

    bool bAllRequiredDone = true;
    for (const FQuestObjectiveDefinition& Obj : Def->Objectives)
    {
        if (Obj.bOptional)
        {
            continue;
        }
        const int32* Val = Progress->ObjectiveCounts.Find(Obj.ObjectiveId);
        if (!Val || *Val < Obj.RequiredCount)
        {
            bAllRequiredDone = false;
            break;
        }
    }

    if (bAllRequiredDone)
    {
        SetStateInternal(QuestId, EQuestState::ObjectiveCompleted);
    }
    return true;
}

bool UQuestSubsystem::CompleteQuest(FName QuestId)
{
    FQuestRuntimeProgress* Progress = ProgressMap.Find(QuestId);
    const FQuestDefinitionRow* Def = Definitions.Find(QuestId);
    if (!Progress || !Def)
    {
        return false;
    }
    if (Progress->State != EQuestState::Active && Progress->State != EQuestState::ObjectiveCompleted)
    {
        return false;
    }

    SetStateInternal(QuestId, EQuestState::Completed);
    if (!Def->CheckpointTagOnComplete.IsNone())
    {
        OnCheckpointTriggered.Broadcast(Def->CheckpointTagOnComplete);
    }
    RefreshAvailability();
    return true;
}

bool UQuestSubsystem::FailQuest(FName QuestId)
{
    FQuestRuntimeProgress* Progress = ProgressMap.Find(QuestId);
    if (!Progress || Progress->State == EQuestState::Completed)
    {
        return false;
    }
    SetStateInternal(QuestId, EQuestState::Failed);
    return true;
}

EQuestState UQuestSubsystem::GetQuestState(FName QuestId) const
{
    if (const FQuestRuntimeProgress* Progress = ProgressMap.Find(QuestId))
    {
        return Progress->State;
    }
    return EQuestState::Unavailable;
}

FName UQuestSubsystem::GetActiveMainQuestId() const
{
    for (const TPair<FName, FQuestRuntimeProgress>& Pair : ProgressMap)
    {
        if (Pair.Value.State == EQuestState::Active || Pair.Value.State == EQuestState::ObjectiveCompleted)
        {
            if (const FQuestDefinitionRow* Def = Definitions.Find(Pair.Key))
            {
                if (Def->bIsMainQuest)
                {
                    return Pair.Key;
                }
            }
        }
    }
    return NAME_None;
}

bool UQuestSubsystem::GetQuestDefinition(FName QuestId, FQuestDefinitionRow& OutDef) const
{
    if (const FQuestDefinitionRow* Found = Definitions.Find(QuestId))
    {
        OutDef = *Found;
        return true;
    }
    return false;
}

TArray<FQuestRuntimeProgress> UQuestSubsystem::ExportProgressForSave() const
{
    TArray<FQuestRuntimeProgress> OutArray;
    ProgressMap.GenerateValueArray(OutArray);
    return OutArray;
}

void UQuestSubsystem::RestoreProgressFromSave(const TArray<FQuestRuntimeProgress>& SavedProgress)
{
    for (const FQuestRuntimeProgress& Entry : SavedProgress)
    {
        if (!Entry.QuestId.IsNone())
        {
            ProgressMap.Add(Entry.QuestId, Entry);
            OnQuestStateChanged.Broadcast(Entry.QuestId, Entry.State);
        }
    }
    RefreshAvailability();
}

void UQuestSubsystem::RefreshAvailability()
{
    for (const TPair<FName, FQuestDefinitionRow>& Pair : Definitions)
    {
        FQuestRuntimeProgress* Progress = ProgressMap.Find(Pair.Key);
        if (!Progress || Progress->State != EQuestState::Unavailable)
        {
            continue;
        }
        if (Pair.Value.PrerequisiteQuestId.IsNone() || GetQuestState(Pair.Value.PrerequisiteQuestId) == EQuestState::Completed)
        {
            SetStateInternal(Pair.Key, EQuestState::Available);
        }
    }
}

void UQuestSubsystem::SetStateInternal(FName QuestId, EQuestState NewState)
{
    if (FQuestRuntimeProgress* Progress = ProgressMap.Find(QuestId))
    {
        if (Progress->State == NewState)
        {
            return;
        }
        Progress->State = NewState;
        UE_LOG(LogRamayanaQuest, Log, TEXT("Quest %s -> state %d"), *QuestId.ToString(), static_cast<int32>(NewState));
        OnQuestStateChanged.Broadcast(QuestId, NewState);
    }
}
