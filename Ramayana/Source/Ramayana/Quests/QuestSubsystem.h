// Ramayana — The Divine Journey
// QuestSubsystem.h — Offline GameInstanceSubsystem driving Panchavati quests & checkpoints.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Quests/QuestTypes.h"
#include "QuestSubsystem.generated.h"

class UDataTable;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnQuestStateChanged, FName, QuestId, EQuestState, NewState);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FOnQuestObjectiveUpdated, FName, QuestId, FName, ObjectiveId, int32, CurrentCount);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnQuestCheckpointTriggered, FName, CheckpointTag);

UCLASS()
class RAMAYANA_API UQuestSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;

    UFUNCTION(BlueprintCallable, Category = "Quests")
    void LoadQuestTable(UDataTable* InQuestTable);

    UFUNCTION(BlueprintCallable, Category = "Quests")
    void RegisterDefaultPanchavatiQuests();

    UFUNCTION(BlueprintCallable, Category = "Quests")
    bool StartQuest(FName QuestId);

    UFUNCTION(BlueprintCallable, Category = "Quests")
    bool AdvanceObjective(FName QuestId, FName ObjectiveId, int32 Delta = 1);

    UFUNCTION(BlueprintCallable, Category = "Quests")
    bool CompleteQuest(FName QuestId);

    UFUNCTION(BlueprintCallable, Category = "Quests")
    bool FailQuest(FName QuestId);

    UFUNCTION(BlueprintPure, Category = "Quests")
    EQuestState GetQuestState(FName QuestId) const;

    UFUNCTION(BlueprintPure, Category = "Quests")
    FName GetActiveMainQuestId() const;

    UFUNCTION(BlueprintPure, Category = "Quests")
    bool GetQuestDefinition(FName QuestId, FQuestDefinitionRow& OutDef) const;

    UFUNCTION(BlueprintPure, Category = "Quests|Save")
    TArray<FQuestRuntimeProgress> ExportProgressForSave() const;

    UFUNCTION(BlueprintCallable, Category = "Quests|Save")
    void RestoreProgressFromSave(const TArray<FQuestRuntimeProgress>& SavedProgress);

    UPROPERTY(BlueprintAssignable, Category = "Quests|Events")
    FOnQuestStateChanged OnQuestStateChanged;

    UPROPERTY(BlueprintAssignable, Category = "Quests|Events")
    FOnQuestObjectiveUpdated OnQuestObjectiveUpdated;

    UPROPERTY(BlueprintAssignable, Category = "Quests|Events")
    FOnQuestCheckpointTriggered OnCheckpointTriggered;

protected:
    UPROPERTY()
    TMap<FName, FQuestDefinitionRow> Definitions;

    UPROPERTY()
    TMap<FName, FQuestRuntimeProgress> ProgressMap;

    void RefreshAvailability();
    void SetStateInternal(FName QuestId, EQuestState NewState);
};
