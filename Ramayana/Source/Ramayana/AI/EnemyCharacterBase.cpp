// Ramayana — The Divine Journey
// EnemyCharacterBase.cpp — Archetype initialization & melee/ranged attack execution.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "AI/EnemyCharacterBase.h"
#include "AI/EnemyAIController.h"
#include "Combat/ArrowProjectile.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/World.h"
#include "Ramayana.h"

AEnemyCharacterBase::AEnemyCharacterBase()
{
    FactionTag = TEXT("DandakaHostile");
    AIControllerClass = AEnemyAIController::StaticClass();
    AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
    ArrowProjectileClass = AArrowProjectile::StaticClass();
    ActiveProfile = MakeDefaultProfile(Archetype);
}

FEnemyArchetypeProfile AEnemyCharacterBase::MakeDefaultProfile(EEnemyArchetype InArchetype)
{
    FEnemyArchetypeProfile Profile;
    Profile.Archetype = InArchetype;

    switch (InArchetype)
    {
    case EEnemyArchetype::ScoutSkirmisher:
        Profile.MaxHealth = 70.0f;
        Profile.MoveSpeed = 410.0f;
        Profile.AttackRange = 175.0f;
        Profile.AttackDamage = 12.0f;
        Profile.TelegraphDuration = 0.40f;
        Profile.AttackCooldown = 1.65f;
        Profile.RetreatHealthRatio = 0.22f;
        Profile.bIsRanged = false;
        Profile.bCanDefend = true;
        Profile.TelegraphIntensity = ERamayanaTelegraphIntensity::Standard;
        break;

    case EEnemyArchetype::HeavyMaceGuardian:
        Profile.MaxHealth = 145.0f;
        Profile.MoveSpeed = 280.0f;
        Profile.AttackRange = 230.0f;
        Profile.AttackDamage = 26.0f;
        Profile.TelegraphDuration = 0.78f;
        Profile.AttackCooldown = 2.6f;
        Profile.RetreatHealthRatio = 0.08f;
        Profile.bIsRanged = false;
        Profile.bCanDefend = true;
        Profile.TelegraphIntensity = ERamayanaTelegraphIntensity::Heavy;
        break;

    case EEnemyArchetype::BowHunter:
        Profile.MaxHealth = 65.0f;
        Profile.MoveSpeed = 350.0f;
        Profile.AttackRange = 1250.0f;
        Profile.AttackDamage = 15.0f;
        Profile.TelegraphDuration = 0.65f;
        Profile.AttackCooldown = 2.4f;
        Profile.RetreatHealthRatio = 0.28f;
        Profile.bIsRanged = true;
        Profile.bCanDefend = false;
        Profile.TelegraphIntensity = ERamayanaTelegraphIntensity::Standard;
        break;
    }

    return Profile;
}

void AEnemyCharacterBase::BeginPlay()
{
    HomeLocation = GetActorLocation();
    ApplyArchetypeProfile(Archetype);
    Super::BeginPlay();
}

void AEnemyCharacterBase::ApplyArchetypeProfile(EEnemyArchetype NewArchetype)
{
    Archetype = NewArchetype;
    ActiveProfile = MakeDefaultProfile(NewArchetype);
    MaxHealth = ActiveProfile.MaxHealth;
    CurrentHealth = MaxHealth;

    if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
    {
        MoveComp->MaxWalkSpeed = ActiveProfile.MoveSpeed;
    }
}

void AEnemyCharacterBase::ExecuteTelegraphedAttack(AActor* TargetActor)
{
    if (!IsAlive() || !TargetActor)
    {
        return;
    }

    BP_OnTelegraphStarted(ActiveProfile.TelegraphIntensity, ActiveProfile.TelegraphDuration);

    const FVector ToTarget = (TargetActor->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
    SetActorRotation(ToTarget.Rotation());

    if (ActiveProfile.bIsRanged && ArrowProjectileClass)
    {
        if (UWorld* World = GetWorld())
        {
            const FVector SpawnLoc = GetActorLocation() + ToTarget * 70.0 + FVector(0.0, 0.0, 50.0);
            const FVector AimDir = (TargetActor->GetActorLocation() + FVector(0.0, 0.0, 35.0) - SpawnLoc).GetSafeNormal();

            FActorSpawnParameters Params;
            Params.Owner = this;
            Params.Instigator = this;
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

            if (AArrowProjectile* Arrow = World->SpawnActor<AArrowProjectile>(ArrowProjectileClass, SpawnLoc, AimDir.Rotation(), Params))
            {
                FRamayanaDamagePayload Payload;
                Payload.BaseDamage = ActiveProfile.AttackDamage;
                Payload.AttackType = ERamayanaAttackType::Arrow;
                Payload.TelegraphIntensity = ActiveProfile.TelegraphIntensity;
                Payload.InstigatorActor = this;
                Payload.bCanBeGuarded = true;
                Payload.bCanBeParried = true;
                Arrow->InitializeArrow(Payload, AimDir, 0.9f);
            }
        }
        return;
    }

    // Melee strike resolution within archetype reach
    const double Dist = FVector::Dist(GetActorLocation(), TargetActor->GetActorLocation());
    if (Dist <= ActiveProfile.AttackRange + 65.0)
    {
        if (ARamayanaCharacterBase* Victim = Cast<ARamayanaCharacterBase>(TargetActor))
        {
            FRamayanaDamagePayload Payload;
            Payload.BaseDamage = ActiveProfile.AttackDamage;
            Payload.AttackType = (Archetype == EEnemyArchetype::HeavyMaceGuardian)
                ? ERamayanaAttackType::HeavyMelee
                : ERamayanaAttackType::LightMelee;
            Payload.TelegraphIntensity = ActiveProfile.TelegraphIntensity;
            Payload.KnockbackStrength = (Archetype == EEnemyArchetype::HeavyMaceGuardian) ? 320.0f : 160.0f;
            Payload.ImpactLocation = TargetActor->GetActorLocation();
            Payload.HitDirection = ToTarget;
            Payload.InstigatorActor = this;
            Victim->ReceiveCombatDamage(Payload);
        }
    }
}
