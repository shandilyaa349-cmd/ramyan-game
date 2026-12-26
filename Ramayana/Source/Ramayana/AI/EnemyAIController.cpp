// Ramayana — The Divine Journey
// EnemyAIController.cpp — Deterministic, readable enemy combat AI.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "AI/EnemyAIController.h"
#include "AI/EnemyCharacterBase.h"
#include "Kismet/GameplayStatics.h"
#include "Navigation/PathFollowingComponent.h"
#include "Ramayana.h"

AEnemyAIController::AEnemyAIController()
{
    PrimaryActorTick.bCanEverTick = true;
}

void AEnemyAIController::OnPossess(APawn* InPawn)
{
    Super::OnPossess(InPawn);
    SetEnemyState(EEnemyAIState::Idle);
}

void AEnemyAIController::SetEnemyState(EEnemyAIState NewState)
{
    if (CurrentState == NewState)
    {
        return;
    }
    CurrentState = NewState;
    StateTimer = 0.0f;
    bAttackInWindup = false;

    if (AEnemyCharacterBase* SelfEnemy = Cast<AEnemyCharacterBase>(GetPawn()))
    {
        if (NewState == EEnemyAIState::Defend)
        {
            SelfEnemy->SetCombatState(ERamayanaCombatState::Guarding);
        }
        else if (SelfEnemy->GetCombatState() == ERamayanaCombatState::Guarding)
        {
            SelfEnemy->SetCombatState(ERamayanaCombatState::Idle);
        }
    }

    if (NewState == EEnemyAIState::Idle || NewState == EEnemyAIState::Defend || NewState == EEnemyAIState::Attack)
    {
        StopMovement();
    }
    OnStateChanged.Broadcast(NewState);
}

void AEnemyAIController::NotifyNoiseOrSight(const FVector& Location)
{
    LastKnownLocation = Location;
    if (CurrentState == EEnemyAIState::Idle || CurrentState == EEnemyAIState::Patrol)
    {
        SetEnemyState(EEnemyAIState::Investigate);
    }
}

void AEnemyAIController::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);

    AEnemyCharacterBase* SelfEnemy = Cast<AEnemyCharacterBase>(GetPawn());
    if (!SelfEnemy || !SelfEnemy->IsAlive())
    {
        StopMovement();
        return;
    }

    if (SelfEnemy->GetCombatState() == ERamayanaCombatState::Staggered)
    {
        StopMovement();
        bAttackInWindup = false;
        return;
    }

    APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0);
    StateTimer += DeltaSeconds;
    AttackCooldownTimer = FMath::Max(0.0f, AttackCooldownTimer - DeltaSeconds);

    // Check leash to home camp
    if (CurrentState != EEnemyAIState::Reset && CurrentState != EEnemyAIState::Patrol && CurrentState != EEnemyAIState::Idle)
    {
        if (FVector::Dist(SelfEnemy->GetActorLocation(), SelfEnemy->GetHomeLocation()) > LeashDistance)
        {
            SetEnemyState(EEnemyAIState::Reset);
        }
    }

    switch (CurrentState)
    {
    case EEnemyAIState::Idle:        UpdateIdle(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Patrol:      UpdatePatrol(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Investigate: UpdateInvestigate(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Pursue:      UpdatePursue(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Attack:      UpdateAttack(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Defend:      UpdateDefend(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Retreat:     UpdateRetreat(DeltaSeconds, SelfEnemy, PlayerPawn); break;
    case EEnemyAIState::Reset:       UpdateReset(DeltaSeconds, SelfEnemy); break;
    }
}

void AEnemyAIController::UpdateIdle(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (CanDetectPlayer(SelfEnemy, PlayerPawn))
    {
        LastKnownLocation = PlayerPawn->GetActorLocation();
        SetEnemyState(EEnemyAIState::Pursue);
        return;
    }
    if (StateTimer > 1.5f && SelfEnemy->GetPatrolPoints().Num() > 0)
    {
        SetEnemyState(EEnemyAIState::Patrol);
    }
}

void AEnemyAIController::UpdatePatrol(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (CanDetectPlayer(SelfEnemy, PlayerPawn))
    {
        LastKnownLocation = PlayerPawn->GetActorLocation();
        SetEnemyState(EEnemyAIState::Pursue);
        return;
    }

    const TArray<FVector>& Points = SelfEnemy->GetPatrolPoints();
    if (Points.Num() == 0)
    {
        SetEnemyState(EEnemyAIState::Idle);
        return;
    }

    const FVector TargetPt = Points[PatrolIndex % Points.Num()];
    if (FVector::Dist2D(SelfEnemy->GetActorLocation(), TargetPt) < 120.0)
    {
        PatrolIndex = (PatrolIndex + 1) % Points.Num();
        SetEnemyState(EEnemyAIState::Idle);
        return;
    }
    MoveSafelyTo(TargetPt, 90.0f);
}

void AEnemyAIController::UpdateInvestigate(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (CanDetectPlayer(SelfEnemy, PlayerPawn))
    {
        LastKnownLocation = PlayerPawn->GetActorLocation();
        SetEnemyState(EEnemyAIState::Pursue);
        return;
    }

    if (FVector::Dist2D(SelfEnemy->GetActorLocation(), LastKnownLocation) > 150.0)
    {
        MoveSafelyTo(LastKnownLocation, 110.0f);
    }
    else if (StateTimer > InvestigateDuration)
    {
        SetEnemyState(EEnemyAIState::Reset);
    }
}

void AEnemyAIController::UpdatePursue(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (!PlayerPawn)
    {
        SetEnemyState(EEnemyAIState::Reset);
        return;
    }

    const FEnemyArchetypeProfile& Profile = SelfEnemy->GetArchetypeProfile();
    if (SelfEnemy->GetHealthRatio() <= Profile.RetreatHealthRatio)
    {
        SetEnemyState(EEnemyAIState::Retreat);
        return;
    }

    LastKnownLocation = PlayerPawn->GetActorLocation();
    const double Dist = FVector::Dist(SelfEnemy->GetActorLocation(), PlayerPawn->GetActorLocation());
    if (Dist <= Profile.AttackRange && AttackCooldownTimer <= 0.0f)
    {
        SetEnemyState(EEnemyAIState::Attack);
        return;
    }
    if (Dist > SightRadius * 1.45f)
    {
        SetEnemyState(EEnemyAIState::Investigate);
        return;
    }

    MoveSafelyTo(PlayerPawn->GetActorLocation(), Profile.AttackRange * 0.8f);
}

void AEnemyAIController::UpdateAttack(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (!PlayerPawn)
    {
        SetEnemyState(EEnemyAIState::Reset);
        return;
    }

    const FEnemyArchetypeProfile& Profile = SelfEnemy->GetArchetypeProfile();
    const FVector ToTarget = (PlayerPawn->GetActorLocation() - SelfEnemy->GetActorLocation()).GetSafeNormal2D();
    SelfEnemy->SetActorRotation(ToTarget.Rotation());

    if (!bAttackInWindup)
    {
        bAttackInWindup = true;
        TelegraphTimer = Profile.TelegraphDuration;
        SelfEnemy->SetCombatState(ERamayanaCombatState::Telegraph);
        return;
    }

    TelegraphTimer -= DeltaSeconds;
    if (TelegraphTimer <= 0.0f)
    {
        bAttackInWindup = false;
        SelfEnemy->SetCombatState(ERamayanaCombatState::Attacking);
        SelfEnemy->ExecuteTelegraphedAttack(PlayerPawn);
        AttackCooldownTimer = Profile.AttackCooldown;
        SelfEnemy->SetCombatState(ERamayanaCombatState::Idle);

        if (Profile.bCanDefend && FMath::FRand() < 0.3f)
        {
            SetEnemyState(EEnemyAIState::Defend);
        }
        else
        {
            SetEnemyState(EEnemyAIState::Pursue);
        }
    }
}

void AEnemyAIController::UpdateDefend(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (PlayerPawn)
    {
        const FVector ToTarget = (PlayerPawn->GetActorLocation() - SelfEnemy->GetActorLocation()).GetSafeNormal2D();
        SelfEnemy->SetActorRotation(ToTarget.Rotation());
    }
    if (StateTimer >= DefendDuration)
    {
        SetEnemyState(EEnemyAIState::Pursue);
    }
}

void AEnemyAIController::UpdateRetreat(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn)
{
    if (!PlayerPawn)
    {
        SetEnemyState(EEnemyAIState::Reset);
        return;
    }

    const FVector Away = (SelfEnemy->GetActorLocation() - PlayerPawn->GetActorLocation()).GetSafeNormal2D();
    const FVector RetreatGoal = SelfEnemy->GetActorLocation() + Away * 500.0;
    MoveSafelyTo(RetreatGoal, 80.0f);

    if (StateTimer > 2.2f || FVector::Dist(SelfEnemy->GetActorLocation(), PlayerPawn->GetActorLocation()) > 950.0)
    {
        SetEnemyState(EEnemyAIState::Reset);
    }
}

void AEnemyAIController::UpdateReset(float DeltaSeconds, AEnemyCharacterBase* SelfEnemy)
{
    const FVector Home = SelfEnemy->GetHomeLocation();
    if (FVector::Dist2D(SelfEnemy->GetActorLocation(), Home) < 140.0)
    {
        SelfEnemy->RestoreFullVitals();
        SetEnemyState(EEnemyAIState::Idle);
        return;
    }
    MoveSafelyTo(Home, 100.0f);
}

bool AEnemyAIController::CanDetectPlayer(AEnemyCharacterBase* SelfEnemy, APawn* PlayerPawn) const
{
    if (!SelfEnemy || !PlayerPawn)
    {
        return false;
    }
    const double Dist = FVector::Dist(SelfEnemy->GetActorLocation(), PlayerPawn->GetActorLocation());
    return Dist <= SightRadius && LineOfSightTo(PlayerPawn);
}

void AEnemyAIController::MoveSafelyTo(const FVector& Goal, float AcceptanceRadius)
{
    const EPathFollowingRequestResult::Type Result = MoveToLocation(Goal, AcceptanceRadius, true, true, true, true);
    if (Result == EPathFollowingRequestResult::Failed)
    {
        const FVector Dir = (Goal - GetPawn()->GetActorLocation()).GetSafeNormal2D();
        GetPawn()->AddMovementInput(Dir, 1.0f);
    }
}
