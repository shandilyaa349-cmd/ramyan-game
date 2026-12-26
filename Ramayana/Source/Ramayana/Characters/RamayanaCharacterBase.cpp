// Ramayana — The Divine Journey
// RamayanaCharacterBase.cpp — Base character combat, stamina, parry, and hit reaction logic.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Characters/RamayanaCharacterBase.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Ramayana.h"

ARamayanaCharacterBase::ARamayanaCharacterBase()
{
    PrimaryActorTick.bCanEverTick = true;

    if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
    {
        MoveComp->bOrientRotationToMovement = true;
        MoveComp->RotationRate = FRotator(0.0, 540.0, 0.0);
        MoveComp->MaxAcceleration = 1800.0f;
        MoveComp->BrakingDecelerationWalking = 1600.0f;
        MoveComp->BrakingFrictionFactor = 1.5f;
        MoveComp->GroundFriction = 8.0f;
    }

    bUseControllerRotationPitch = false;
    bUseControllerRotationYaw = false;
    bUseControllerRotationRoll = false;
}

void ARamayanaCharacterBase::BeginPlay()
{
    Super::BeginPlay();
    CurrentHealth = MaxHealth;
    CurrentStamina = MaxStamina;
    CombatState = ERamayanaCombatState::Idle;

    OnHealthChanged.Broadcast(CurrentHealth, MaxHealth);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
}

void ARamayanaCharacterBase::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);

    if (!IsAlive())
    {
        return;
    }

    if (CombatState == ERamayanaCombatState::ParryWindow)
    {
        ParryTimeRemaining -= DeltaSeconds;
        if (ParryTimeRemaining <= 0.0f)
        {
            SetCombatState(ERamayanaCombatState::Guarding);
        }
    }
    else if (CombatState == ERamayanaCombatState::Staggered)
    {
        StaggerTimeRemaining -= DeltaSeconds;
        if (StaggerTimeRemaining <= 0.0f)
        {
            SetCombatState(ERamayanaCombatState::Idle);
        }
    }

    UpdateStaminaRegen(DeltaSeconds);
}

void ARamayanaCharacterBase::UpdateStaminaRegen(float DeltaSeconds)
{
    TimeSinceLastStaminaSpend += DeltaSeconds;
    if (TimeSinceLastStaminaSpend < StaminaRegenDelay)
    {
        return;
    }

    const float EffectiveRate = (CombatState == ERamayanaCombatState::Guarding)
        ? StaminaRegenRate * 0.25f
        : StaminaRegenRate;

    if (CurrentStamina < MaxStamina)
    {
        CurrentStamina = FMath::Min(MaxStamina, CurrentStamina + EffectiveRate * DeltaSeconds);
        OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
    }
}

bool ARamayanaCharacterBase::ConsumeStamina(float Amount)
{
    if (Amount <= 0.0f)
    {
        return true;
    }
    if (CurrentStamina < Amount)
    {
        return false;
    }

    CurrentStamina = FMath::Max(0.0f, CurrentStamina - Amount);
    TimeSinceLastStaminaSpend = 0.0f;
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
    return true;
}

void ARamayanaCharacterBase::RestoreHealth(float Amount)
{
    if (!IsAlive() || Amount <= 0.0f)
    {
        return;
    }
    CurrentHealth = FMath::Min(MaxHealth, CurrentHealth + Amount);
    OnHealthChanged.Broadcast(CurrentHealth, MaxHealth);
}

void ARamayanaCharacterBase::RestoreFullVitals()
{
    CurrentHealth = MaxHealth;
    CurrentStamina = MaxStamina;
    if (CombatState == ERamayanaCombatState::Defeated)
    {
        if (UCapsuleComponent* Capsule = GetCapsuleComponent())
        {
            Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        }
    }
    SetCombatState(ERamayanaCombatState::Idle);
    OnHealthChanged.Broadcast(CurrentHealth, MaxHealth);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
}

void ARamayanaCharacterBase::ApplySavedVitals(float SavedHealth, float SavedStamina)
{
    const float SafeHealth = (FMath::IsFinite(SavedHealth) && SavedHealth > 0.0f)
        ? FMath::Clamp(SavedHealth, 1.0f, MaxHealth)
        : MaxHealth;
    const float SafeStamina = (FMath::IsFinite(SavedStamina) && SavedStamina >= 0.0f)
        ? FMath::Clamp(SavedStamina, 0.0f, MaxStamina)
        : MaxStamina;

    CurrentHealth = SafeHealth;
    CurrentStamina = SafeStamina;
    if (CombatState == ERamayanaCombatState::Defeated)
    {
        if (UCapsuleComponent* Capsule = GetCapsuleComponent())
        {
            Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        }
    }
    SetCombatState(ERamayanaCombatState::Idle);
    OnHealthChanged.Broadcast(CurrentHealth, MaxHealth);
    OnStaminaChanged.Broadcast(CurrentStamina, MaxStamina);
}

void ARamayanaCharacterBase::SetCombatState(ERamayanaCombatState NewState)
{
    if (CombatState == NewState)
    {
        return;
    }
    CombatState = NewState;
    if (NewState == ERamayanaCombatState::ParryWindow)
    {
        ParryTimeRemaining = ParryWindowDuration;
    }
    OnCombatStateChanged.Broadcast(NewState);
}

bool ARamayanaCharacterBase::IsAttackFromFront(const FVector& HitDirection) const
{
    if (HitDirection.IsNearlyZero())
    {
        return true;
    }
    const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
    const FVector Incoming = (-HitDirection).GetSafeNormal2D();
    return FVector::DotProduct(Forward, Incoming) > 0.15;
}

FRamayanaCombatFeedbackEvent ARamayanaCharacterBase::ReceiveCombatDamage(const FRamayanaDamagePayload& Payload)
{
    FRamayanaCombatFeedbackEvent Event;
    Event.Location = Payload.ImpactLocation.IsNearlyZero() ? GetActorLocation() : Payload.ImpactLocation;

    if (!IsAlive())
    {
        Event.Result = ERamayanaHitResult::Ignored;
        return Event;
    }

    // Friendly fire prevention using faction tag
    if (const ARamayanaCharacterBase* Attacker = Cast<ARamayanaCharacterBase>(Payload.InstigatorActor.Get()))
    {
        if (FactionTag != TEXT("Neutral") && Attacker->GetFactionTag() == FactionTag)
        {
            Event.Result = ERamayanaHitResult::Ignored;
            return Event;
        }
    }

    if (CombatState == ERamayanaCombatState::Dodging)
    {
        Event.Result = ERamayanaHitResult::Dodged;
        Event.FeedbackCueTag = TEXT("dodge_whoosh");
        OnCombatFeedback.Broadcast(Event);
        BP_OnCombatFeedback(Event);
        return Event;
    }

    const bool bFromFront = IsAttackFromFront(Payload.HitDirection);

    // Parry window check
    if (Payload.bCanBeParried && bFromFront && CombatState == ERamayanaCombatState::ParryWindow)
    {
        Event.Result = ERamayanaHitResult::Parried;
        Event.FeedbackCueTag = TEXT("parry_bronze_chime");
        if (ARamayanaCharacterBase* Attacker = Cast<ARamayanaCharacterBase>(Payload.InstigatorActor.Get()))
        {
            Attacker->StaggerTimeRemaining = 1.1f;
            Attacker->SetCombatState(ERamayanaCombatState::Staggered);
        }
        OnCombatFeedback.Broadcast(Event);
        BP_OnCombatFeedback(Event);
        return Event;
    }

    // Guard check
    if (Payload.bCanBeGuarded && bFromFront && CombatState == ERamayanaCombatState::Guarding)
    {
        if (ConsumeStamina(Payload.StaminaDrainOnGuard))
        {
            const float ChipDamage = Payload.BaseDamage * GuardDamageMultiplier;
            CurrentHealth = FMath::Max(1.0f, CurrentHealth - ChipDamage);
            Event.Result = ERamayanaHitResult::Guarded;
            Event.AppliedDamage = ChipDamage;
            Event.FeedbackCueTag = TEXT("guard_spark");
            OnHealthChanged.Broadcast(CurrentHealth, MaxHealth);
            OnCombatFeedback.Broadcast(Event);
            BP_OnCombatFeedback(Event);
            return Event;
        }
        // Guard broken
        StaggerTimeRemaining = 0.75f;
        SetCombatState(ERamayanaCombatState::Staggered);
    }

    // Standard hit resolution
    CurrentHealth = FMath::Max(0.0f, CurrentHealth - Payload.BaseDamage);
    Event.AppliedDamage = Payload.BaseDamage;
    OnHealthChanged.Broadcast(CurrentHealth, MaxHealth);

    if (CurrentHealth <= 0.0f)
    {
        Event.Result = ERamayanaHitResult::Defeated;
        Event.FeedbackCueTag = TEXT("defeat_vanish_dust");
        HandleDefeated();
    }
    else
    {
        Event.Result = ERamayanaHitResult::Hit;
        Event.FeedbackCueTag = TEXT("hit_impact_spark");
        StaggerTimeRemaining = FMath::Max(StaggerTimeRemaining, Payload.StaggerDuration);
        SetCombatState(ERamayanaCombatState::Staggered);

        if (Payload.KnockbackStrength > 0.0f)
        {
            const FVector KnockDir = Payload.HitDirection.GetSafeNormal2D();
            LaunchCharacter(KnockDir * Payload.KnockbackStrength, true, false);
        }
    }

    OnCombatFeedback.Broadcast(Event);
    BP_OnCombatFeedback(Event);
    return Event;
}

void ARamayanaCharacterBase::HandleDefeated()
{
    SetCombatState(ERamayanaCombatState::Defeated);
    if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
    {
        MoveComp->StopMovementImmediately();
        MoveComp->DisableMovement();
    }
    if (UCapsuleComponent* Capsule = GetCapsuleComponent())
    {
        Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
    OnDefeated.Broadcast(this);
}
