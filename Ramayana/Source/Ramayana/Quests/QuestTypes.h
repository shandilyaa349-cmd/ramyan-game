// Ramayana — The Divine Journey
// QuestTypes.h — DataTable/DataAsset-driven quest state schema.
// States: Unavailable / Available / Active / ObjectiveCompleted / Completed / Failed.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/DataTable.h"
#include "QuestTypes.generated.h"

UENUM(BlueprintType)
enum class EQuestState : uint8
{
    Unavailable        UMETA(DisplayName = "Unavailable"),
    Available          UMETA(DisplayName = "Available"),
    Active             UMETA(DisplayName = "Active"),
    ObjectiveCompleted UMETA(DisplayName = "Objective Completed"),
    Completed          UMETA(DisplayName = "Completed"),
    Failed             UMETA(DisplayName = "Failed")
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FQuestObjectiveDefinition
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName ObjectiveId = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName DescriptionLocKey = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    int32 RequiredCount = 1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    bool bOptional = false;
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FQuestDefinitionRow : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName QuestId = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName TitleLocKey = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName SummaryLocKey = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    bool bIsMainQuest = true;

    /** Distinguishes traditional epic narrative beats from invented optional fiction. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    bool bIsOriginalSideFiction = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName PrerequisiteQuestId = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    TArray<FQuestObjectiveDefinition> Objectives;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName CheckpointTagOnStart = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName CheckpointTagOnComplete = NAME_None;
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FQuestRuntimeProgress
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    FName QuestId = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    EQuestState State = EQuestState::Unavailable;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Quest")
    TMap<FName, int32> ObjectiveCounts;
};

UCLASS(BlueprintType)
class RAMAYANA_API UQuestDataAsset : public UDataAsset
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quest")
    FQuestDefinitionRow Definition;
};
