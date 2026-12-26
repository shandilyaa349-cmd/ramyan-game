// Ramayana — The Divine Journey
// CombatTypes.h — Shared combat enums, telegraphs, parry window, and damage payloads.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).
// Respectful traditional combat framing: non-gratuitous feedback (sparks, knockback, stance break).

#pragma once

#include "CoreMinimal.h"
#include "CombatTypes.generated.h"

UENUM(BlueprintType)
enum class ERamayanaAttackType : uint8
{
    None       UMETA(DisplayName = "None"),
    LightMelee UMETA(DisplayName = "Light Melee"),
    HeavyMelee UMETA(DisplayName = "Heavy Melee"),
    Arrow      UMETA(DisplayName = "Arrow"),
    ChargedBow UMETA(DisplayName = "Charged Bow")
};

UENUM(BlueprintType)
enum class ERamayanaCombatState : uint8
{
    Idle        UMETA(DisplayName = "Idle"),
    Telegraph   UMETA(DisplayName = "Telegraph"),
    Attacking   UMETA(DisplayName = "Attacking"),
    Recovering  UMETA(DisplayName = "Recovering"),
    Guarding    UMETA(DisplayName = "Guarding"),
    ParryWindow UMETA(DisplayName = "Parry Window"),
    Dodging     UMETA(DisplayName = "Dodging"),
    Staggered   UMETA(DisplayName = "Staggered"),
    Defeated    UMETA(DisplayName = "Defeated")
};

UENUM(BlueprintType)
enum class ERamayanaHitResult : uint8
{
    Hit          UMETA(DisplayName = "Hit"),
    Guarded      UMETA(DisplayName = "Guarded"),
    Parried      UMETA(DisplayName = "Parried"),
    Dodged       UMETA(DisplayName = "Dodged"),
    Defeated     UMETA(DisplayName = "Defeated"),
    Ignored      UMETA(DisplayName = "Ignored")
};

UENUM(BlueprintType)
enum class ERamayanaTelegraphIntensity : uint8
{
    Subtle  UMETA(DisplayName = "Subtle"),
    Standard UMETA(DisplayName = "Standard"),
    Heavy   UMETA(DisplayName = "Heavy (Parryable)")
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FRamayanaDamagePayload
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    float BaseDamage = 15.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    float StaminaDrainOnGuard = 12.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    float StaggerDuration = 0.35f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    ERamayanaAttackType AttackType = ERamayanaAttackType::LightMelee;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    ERamayanaTelegraphIntensity TelegraphIntensity = ERamayanaTelegraphIntensity::Standard;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    bool bCanBeParried = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    bool bCanBeGuarded = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    float KnockbackStrength = 220.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    FVector ImpactLocation = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    FVector HitDirection = FVector::ForwardVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    TWeakObjectPtr<AActor> InstigatorActor = nullptr;
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FRamayanaCombatFeedbackEvent
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    ERamayanaHitResult Result = ERamayanaHitResult::Hit;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    float AppliedDamage = 0.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    FVector Location = FVector::ZeroVector;

    /** Non-gratuitous feedback cue tag (e.g., spark, dust, chime, stance_break). */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
    FName FeedbackCueTag = NAME_None;
};
