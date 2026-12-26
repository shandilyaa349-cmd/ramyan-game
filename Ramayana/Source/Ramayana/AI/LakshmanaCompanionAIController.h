// Ramayana — The Divine Journey
// LakshmanaCompanionAIController.h — Companion AI for Lakshmana.
// States: Follow, Wait, Assist, Interact, Regroup, Recover + stuck recovery.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "LakshmanaCompanionAIController.generated.h"

UENUM(BlueprintType)
enum class ELakshmanaAIState : uint8
{
    Follow   UMETA(DisplayName = "Follow"),
    Wait     UMETA(DisplayName = "Wait"),
    Assist   UMETA(DisplayName = "Assist"),
    Interact UMETA(DisplayName = "Interact"),
    Regroup  UMETA(DisplayName = "Regroup"),
    Recover  UMETA(DisplayName = "Recover")
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnLakshmanaStateChanged, ELakshmanaAIState, NewState);

UCLASS(Blueprintable)
class RAMAYANA_API ALakshmanaCompanionAIController : public AAIController
{
    GENERATED_BODY()

public:
    ALakshmanaCompanionAIController();

    virtual void Tick(float DeltaSeconds) override;

    UFUNCTION(BlueprintCallable, Category = "AI|Companion")
    void SetCompanionState(ELakshmanaAIState NewState);

    UFUNCTION(BlueprintPure, Category = "AI|Companion")
    ELakshmanaAIState GetCompanionState() const { return CurrentState; }

    UFUNCTION(BlueprintCallable, Category = "AI|Companion")
    void CommandWaitHere();

    UFUNCTION(BlueprintCallable, Category = "AI|Companion")
    void CommandFollowPlayer();

    UFUNCTION(BlueprintCallable, Category = "AI|Companion")
    void CommandInteractWithActor(AActor* TargetActor);

    UFUNCTION(BlueprintCallable, Category = "AI|Companion")
    void SetAssistTarget(AActor* HostileTarget);

    UPROPERTY(BlueprintAssignable, Category = "AI|Events")
    FOnLakshmanaStateChanged OnStateChanged;

protected:
    virtual void OnPossess(APawn* InPawn) override;

    void UpdateFollow(float DeltaSeconds, APawn* PlayerPawn);
    void UpdateWait(float DeltaSeconds, APawn* PlayerPawn);
    void UpdateAssist(float DeltaSeconds, APawn* PlayerPawn);
    void UpdateInteract(float DeltaSeconds);
    void UpdateRegroup(float DeltaSeconds, APawn* PlayerPawn);
    void UpdateRecover(float DeltaSeconds);
    void CheckStuckRecovery(float DeltaSeconds, APawn* PlayerPawn);
    void MoveTowardLocation(const FVector& Goal, float AcceptanceRadius);
    AActor* FindNearbyHostileForAssist(APawn* PlayerPawn) const;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "AI|Companion")
    ELakshmanaAIState CurrentState = ELakshmanaAIState::Follow;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float FollowIdealDistance = 260.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float RegroupDistance = 1200.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float TeleportRecoverDistance = 2400.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float AssistDetectRadius = 900.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float AssistAttackRange = 210.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float AssistAttackCooldown = 1.6f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float StuckCheckInterval = 2.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float MinMoveDeltaBeforeStuck = 45.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Companion")
    float HostileScanInterval = 0.35f;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "AI|Companion")
    TWeakObjectPtr<AActor> AssistTarget;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "AI|Companion")
    TWeakObjectPtr<AActor> InteractTarget;

    FVector LastCheckedLocation = FVector::ZeroVector;
    float StuckTimer = 0.0f;
    float AssistCooldownRemaining = 0.0f;
    float RecoverTimer = 0.0f;
    float HostileScanAccumulator = 0.0f;
};
