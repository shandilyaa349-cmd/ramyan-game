// Ramayana — The Divine Journey
// EnemyAIController.h — Finite state machine for all 3 enemy archetypes.
// States: Idle, Patrol, Investigate, Pursue, Attack, Defend, Retreat, Reset.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "EnemyAIController.generated.h"

class AEnemyCharacterBase;

UENUM(BlueprintType)
enum class EEnemyAIState : uint8
{
    Idle        UMETA(DisplayName = "Idle"),
    Patrol      UMETA(DisplayName = "Patrol"),
    Investigate UMETA(DisplayName = "Investigate"),
    Pursue      UMETA(DisplayName = "Pursue"),
    Attack      UMETA(DisplayName = "Attack"),
    Defend      UMETA(DisplayName = "Defend"),
    Retreat     UMETA(DisplayName = "Retreat"),
    Reset       UMETA(DisplayName = "Reset")
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnEnemyAIStateChanged, EEnemyAIState, NewState);

UCLASS(Blueprintable)
class RAMAYANA_API AEnemyAIController : public AAIController
{
    GENERATED_BODY()

public:
    AEnemyAIController();

    virtual void Tick(float DeltaSeconds) override;

    UFUNCTION(BlueprintCallable, Category = "AI|Enemy")
    void SetEnemyState(EEnemyAIState NewState);

    UFUNCTION(BlueprintPure, Category = "AI|Enemy")
    EEnemyAIState GetEnemyState() const { return CurrentState; }

    UFUNCTION(BlueprintCallable, Category = "AI|Enemy")
    void NotifyNoiseOrSight(const FVector& Location);

    UPROPERTY(BlueprintAssignable, Category = "AI|Events")
    FOnEnemyAIStateChanged OnStateChanged;

protected:
    virtual void OnPossess(APawn* InPawn) override;

    void UpdateIdle(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdatePatrol(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdateInvestigate(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdatePursue(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdateAttack(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdateDefend(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdateRetreat(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn);
    void UpdateReset(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy);
    bool CanDetectPlayer(AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn) const;
    void MoveSafelyTo(const FVector& Goal, float AcceptanceRadius);

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "AI|Enemy")
    EEnemyAIState CurrentState = EEnemyAIState::Idle;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Enemy")
    float SightRadius = 1550.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Enemy")
    float LeashDistance = 2400.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Enemy")
    float InvestigateDuration = 3.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "AI|Enemy")
    float DefendDuration = 1.1f;

    FVector LastKnownLocation = FVector::ZeroVector;
    int32 PatrolIndex = 0;
    float StateTimer = 0.0f;
    float TelegraphTimer = 0.0f;
    float AttackCooldownTimer = 0.0f;
    bool bAttackInWindup = false;
};
