// Ramayana — The Divine Journey
// PanchavatiGameMode.h — Vertical slice flow orchestrator:
// Intro cinematic trigger -> Checkpoint -> Quests -> Encounter -> Completion.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PanchavatiGameMode.generated.h"

class URamayanaTouchHUDWidget;
class AEnemyCharacterBase;

UENUM(BlueprintType)
enum class EPanchavatiSlicePhase : uint8
{
    IntroCinematic UMETA(DisplayName = "Intro Cinematic"),
    Exploration    UMETA(DisplayName = "Hermitage Exploration"),
    Encounter      UMETA(DisplayName = "Perimeter Encounter"),
    AltarFinale    UMETA(DisplayName = "Altar Completion"),
    Completed      UMETA(DisplayName = "Slice Completed")
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnPanchavatiPhaseChanged, EPanchavatiSlicePhase, NewPhase);

UCLASS(Blueprintable)
class RAMAYANA_API APanchavatiGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    APanchavatiGameMode();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void StartIntroCinematic();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void SkipIntroCinematic();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void NotifyCheckpointReached(FName CheckpointTag, const FTransform& RespawnTransform);

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void NotifyEnemyDefeated(AActor* DefeatedEnemy);

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void NotifyHermitageReached();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void NotifyLakshmanaSpoken();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void NotifyBoundaryMarkerInspected();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void NotifyAltarActivated();

    UFUNCTION(BlueprintCallable, Category = "VerticalSlice")
    void RespawnAtActiveCheckpoint();

    UFUNCTION(BlueprintPure, Category = "VerticalSlice")
    EPanchavatiSlicePhase GetCurrentPhase() const { return CurrentPhase; }

    UPROPERTY(BlueprintAssignable, Category = "VerticalSlice|Events")
    FOnPanchavatiPhaseChanged OnPhaseChanged;

protected:
    virtual void BeginPlay() override;

    void TransitionToPhase(EPanchavatiSlicePhase NewPhase);

    UFUNCTION(BlueprintImplementableEvent, Category = "VerticalSlice|Cinematics")
    void BP_PlayIntroCinematic();

    UFUNCTION(BlueprintImplementableEvent, Category = "VerticalSlice|Cinematics")
    void BP_StopIntroCinematic();

    UFUNCTION(BlueprintImplementableEvent, Category = "VerticalSlice|Events")
    void BP_OnSliceCompleted();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "HUD")
    TSubclassOf<URamayanaTouchHUDWidget> TouchHUDClass;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "HUD")
    TObjectPtr<URamayanaTouchHUDWidget> ActiveHUDWidget;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "VerticalSlice")
    EPanchavatiSlicePhase CurrentPhase = EPanchavatiSlicePhase::IntroCinematic;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "VerticalSlice")
    FName ActiveCheckpointTag = TEXT("CP_PANCHAVATI_START");

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "VerticalSlice")
    FTransform ActiveCheckpointTransform = FTransform::Identity;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "VerticalSlice")
    int32 RequiredScoutsToDefeat = 3;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "VerticalSlice")
    int32 DefeatedScoutCount = 0;
};
