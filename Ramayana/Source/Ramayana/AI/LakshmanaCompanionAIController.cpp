// Ramayana — The Divine Journey
// LakshmanaCompanionAIController.cpp — Reliable companion state machine with stuck recovery.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "AI/LakshmanaCompanionAIController.h"
#include "Characters/RamayanaCharacterBase.h"
#include "Combat/CombatTypes.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "Navigation/PathFollowingComponent.h"
#include "Ramayana.h"

ALakshmanaCompanionAIController::ALakshmanaCompanionAIController()
{
    PrimaryActorTick.bCanEverTick = true;
}

void ALakshmanaCompanionAIController::OnPossess(APawn* InPawn)
{
    Super::OnPossess(InPawn);
    if (InPawn)
    {
        LastCheckedLocation = InPawn->GetActorLocation();
    }
    SetCompanionState(ELakshmanaAIState::Follow);
}

void ALakshmanaCompanionAIController::SetCompanionState(ELakshmanaAIState NewState)
{
    if (CurrentState == NewState)
    {
        return;
    }
    CurrentState = NewState;
    if (NewState == ELakshmanaAIState::Recover)
    {
        RecoverTimer = 0.8f;
    }
    if (NewState == ELakshmanaAIState::Wait)
    {
        StopMovement();
    }
    OnStateChanged.Broadcast(NewState);
}

void ALakshmanaCompanionAIController::CommandWaitHere()
{
    AssistTarget = nullptr;
    InteractTarget = nullptr;
    SetCompanionState(ELakshmanaAIState::Wait);
}

void ALakshmanaCompanionAIController::CommandFollowPlayer()
{
    AssistTarget = nullptr;
    InteractTarget = nullptr;
    SetCompanionState(ELakshmanaAIState::Follow);
}

void ALakshmanaCompanionAIController::CommandInteractWithActor(AActor* TargetActor)
{
    if (!TargetActor)
    {
        return;
    }
    InteractTarget = TargetActor;
    SetCompanionState(ELakshmanaAIState::Interact);
}

void ALakshmanaCompanionAIController::SetAssistTarget(AActor* HostileTarget)
{
    if (!HostileTarget)
    {
        return;
    }
    AssistTarget = HostileTarget;
    SetCompanionState(ELakshmanaAIState::Assist);
}

void ALakshmanaCompanionAIController::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);

    APawn* ControlledPawn = GetPawn();
    APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0);
    if (!ControlledPawn || !PlayerPawn)
    {
        return;
    }

    if (const ARamayanaCharacterBase* SelfChar = Cast<ARamayanaCharacterBase>(ControlledPawn))
    {
        if (!SelfChar->IsAlive())
        {
            StopMovement();
            return;
        }
    }

    AssistCooldownRemaining = FMath::Max(0.0f, AssistCooldownRemaining - DeltaSeconds);

    const double DistToPlayer = FVector::Dist(ControlledPawn->GetActorLocation(), PlayerPawn->GetActorLocation());
    if (CurrentState != ELakshmanaAIState::Wait && DistToPlayer > RegroupDistance && CurrentState != ELakshmanaAIState::Regroup && CurrentState != ELakshmanaAIState::Recover)
    {
        SetCompanionState(ELakshmanaAIState::Regroup);
    }

    switch (CurrentState)
    {
    case ELakshmanaAIState::Follow:
        UpdateFollow(DeltaSeconds, PlayerPawn);
        break;
    case ELakshmanaAIState::Wait:
        UpdateWait(DeltaSeconds, PlayerPawn);
        break;
    case ELakshmanaAIState::Assist:
        UpdateAssist(DeltaSeconds, PlayerPawn);
        break;
    case ELakshmanaAIState::Interact:
        UpdateInteract(DeltaSeconds);
        break;
    case ELakshmanaAIState::Regroup:
        UpdateRegroup(DeltaSeconds, PlayerPawn);
        break;
    case ELakshmanaAIState::Recover:
        UpdateRecover(DeltaSeconds);
        break;
    }

    if (CurrentState == ELakshmanaAIState::Follow || CurrentState == ELakshmanaAIState::Regroup || CurrentState == ELakshmanaAIState::Assist)
    {
        CheckStuckRecovery(DeltaSeconds, PlayerPawn);
    }
}

void ALakshmanaCompanionAIController::UpdateFollow(float DeltaSeconds, APawn* PlayerPawn)
{
    HostileScanAccumulator += DeltaSeconds;
    if (HostileScanAccumulator >= HostileScanInterval)
    {
        HostileScanAccumulator = 0.0f;
        if (AActor* Hostile = FindNearbyHostileForAssist(PlayerPawn))
        {
            AssistTarget = Hostile;
            SetCompanionState(ELakshmanaAIState::Assist);
            return;
        }
    }

    const FVector FollowSpot = PlayerPawn->GetActorLocation() - PlayerPawn->GetActorForwardVector() * FollowIdealDistance + PlayerPawn->GetActorRightVector() * 140.0;
    const double Dist = FVector::Dist(GetPawn()->GetActorLocation(), FollowSpot);
    if (Dist > 120.0)
    {
        MoveTowardLocation(FollowSpot, 90.0f);
    }
    else
    {
        StopMovement();
    }
}

void ALakshmanaCompanionAIController::UpdateWait(float DeltaSeconds, APawn* PlayerPawn)
{
    HostileScanAccumulator += DeltaSeconds;
    if (HostileScanAccumulator < HostileScanInterval)
    {
        return;
    }
    HostileScanAccumulator = 0.0f;

    if (AActor* Hostile = FindNearbyHostileForAssist(GetPawn()))
    {
        if (FVector::Dist(GetPawn()->GetActorLocation(), Hostile->GetActorLocation()) < 450.0)
        {
            AssistTarget = Hostile;
            SetCompanionState(ELakshmanaAIState::Assist);
        }
    }
}

void ALakshmanaCompanionAIController::UpdateAssist(float DeltaSeconds, APawn* PlayerPawn)
{
    ARamayanaCharacterBase* HostileChar = Cast<ARamayanaCharacterBase>(AssistTarget.Get());
    if (!HostileChar || !HostileChar->IsAlive())
    {
        AssistTarget = nullptr;
        SetCompanionState(ELakshmanaAIState::Follow);
        return;
    }

    const double DistToHostile = FVector::Dist(GetPawn()->GetActorLocation(), HostileChar->GetActorLocation());
    if (DistToHostile > AssistAttackRange)
    {
        MoveTowardLocation(HostileChar->GetActorLocation(), AssistAttackRange * 0.75f);
        return;
    }

    StopMovement();
    const FVector ToTarget = (HostileChar->GetActorLocation() - GetPawn()->GetActorLocation()).GetSafeNormal2D();
    GetPawn()->SetActorRotation(ToTarget.Rotation());

    if (AssistCooldownRemaining <= 0.0f)
    {
        AssistCooldownRemaining = AssistAttackCooldown;
        FRamayanaDamagePayload Payload;
        Payload.BaseDamage = 12.0f;
        Payload.StaggerDuration = 0.25f;
        Payload.AttackType = ERamayanaAttackType::LightMelee;
        Payload.HitDirection = ToTarget;
        Payload.ImpactLocation = HostileChar->GetActorLocation();
        Payload.InstigatorActor = GetPawn();
        HostileChar->ReceiveCombatDamage(Payload);
    }
}

void ALakshmanaCompanionAIController::UpdateInteract(float DeltaSeconds)
{
    AActor* Target = InteractTarget.Get();
    if (!Target)
    {
        SetCompanionState(ELakshmanaAIState::Follow);
        return;
    }

    const double Dist = FVector::Dist(GetPawn()->GetActorLocation(), Target->GetActorLocation());
    if (Dist > 160.0)
    {
        MoveTowardLocation(Target->GetActorLocation(), 120.0f);
        return;
    }

    StopMovement();
    UE_LOG(LogRamayanaAI, Log, TEXT("Lakshmana reached interactable: %s"), *Target->GetName());
    InteractTarget = nullptr;
    SetCompanionState(ELakshmanaAIState::Follow);
}

void ALakshmanaCompanionAIController::UpdateRegroup(float DeltaSeconds, APawn* PlayerPawn)
{
    const double DistToPlayer = FVector::Dist(GetPawn()->GetActorLocation(), PlayerPawn->GetActorLocation());
    if (DistToPlayer > TeleportRecoverDistance)
    {
        SetCompanionState(ELakshmanaAIState::Recover);
        return;
    }

    if (DistToPlayer <= FollowIdealDistance * 1.15f)
    {
        SetCompanionState(ELakshmanaAIState::Follow);
        return;
    }

    MoveTowardLocation(PlayerPawn->GetActorLocation(), FollowIdealDistance * 0.8f);
}

void ALakshmanaCompanionAIController::UpdateRecover(float DeltaSeconds)
{
    RecoverTimer -= DeltaSeconds;
    if (RecoverTimer > 0.0f)
    {
        return;
    }

    APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0);
    APawn* ControlledPawn = GetPawn();
    if (PlayerPawn && ControlledPawn)
    {
        const FVector SafeSpot = PlayerPawn->GetActorLocation() - PlayerPawn->GetActorForwardVector() * FollowIdealDistance;
        FVector FinalSpot = SafeSpot;
        if (UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()))
        {
            FNavLocation Projected;
            if (NavSys->ProjectPointToNavigation(SafeSpot, Projected, FVector(250.0, 250.0, 250.0)))
            {
                FinalSpot = Projected.Location;
            }
        }
        ControlledPawn->SetActorLocation(FinalSpot, false, nullptr, ETeleportType::ResetPhysics);
        LastCheckedLocation = FinalSpot;
        UE_LOG(LogRamayanaAI, Log, TEXT("Lakshmana recovered near player."));
    }

    SetCompanionState(ELakshmanaAIState::Follow);
}

void ALakshmanaCompanionAIController::CheckStuckRecovery(float DeltaSeconds, APawn* PlayerPawn)
{
    StuckTimer += DeltaSeconds;
    if (StuckTimer < StuckCheckInterval)
    {
        return;
    }
    StuckTimer = 0.0f;

    const FVector CurrentLoc = GetPawn()->GetActorLocation();
    const double Moved = FVector::Dist2D(CurrentLoc, LastCheckedLocation);
    const double DistToPlayer = FVector::Dist2D(CurrentLoc, PlayerPawn->GetActorLocation());
    LastCheckedLocation = CurrentLoc;

    if (Moved < MinMoveDeltaBeforeStuck && DistToPlayer > FollowIdealDistance * 1.4f)
    {
        UE_LOG(LogRamayanaAI, Warning, TEXT("Lakshmana detected stuck (moved=%.1f cm). Entering Recover."), Moved);
        SetCompanionState(ELakshmanaAIState::Recover);
    }
}

void ALakshmanaCompanionAIController::MoveTowardLocation(const FVector& Goal, float AcceptanceRadius)
{
    const EPathFollowingRequestResult::Type MoveResult = MoveToLocation(Goal, AcceptanceRadius, true, true, true, true);
    if (MoveResult == EPathFollowingRequestResult::Failed)
    {
        // Graceful fallback for greybox levels before NavMesh bake
        const FVector Dir = (Goal - GetPawn()->GetActorLocation()).GetSafeNormal2D();
        GetPawn()->AddMovementInput(Dir, 1.0f);
    }
}

AActor* ALakshmanaCompanionAIController::FindNearbyHostileForAssist(APawn* PlayerPawn) const
{
    UWorld* World = GetWorld();
    ARamayanaCharacterBase* SelfChar = Cast<ARamayanaCharacterBase>(GetPawn());
    if (!World || !SelfChar || !PlayerPawn)
    {
        return nullptr;
    }

    TArray<AActor*> Actors;
    UGameplayStatics::GetAllActorsOfClass(World, ARamayanaCharacterBase::StaticClass(), Actors);

    AActor* Closest = nullptr;
    double BestDistSq = FMath::Square(static_cast<double>(AssistDetectRadius));
    for (AActor* Actor : Actors)
    {
        ARamayanaCharacterBase* Char = Cast<ARamayanaCharacterBase>(Actor);
        if (!Char || !Char->IsAlive() || Char->GetFactionTag() == SelfChar->GetFactionTag() || Char->GetFactionTag() == TEXT("Neutral"))
        {
            continue;
        }
        const double DistSq = FVector::DistSquared(PlayerPawn->GetActorLocation(), Char->GetActorLocation());
        if (DistSq < BestDistSq)
        {
            BestDistSq = DistSq;
            Closest = Char;
        }
    }
    return Closest;
}
