// Ramayana — The Divine Journey
// EnemyCharacterBase.h — Base character with 3 respectful traditional Rakshasa archetype profiles:
//   1. ScoutSkirmisher (forest perimeter scout)
//   2. HeavyMaceGuardian (heavy-weapon temple/border guardian)
//   3. BowHunter (ranged archer)
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Characters/RamayanaCharacterBase.h"
#include "EnemyCharacterBase.generated.h"

class AArrowProjectile;

UENUM(BlueprintType)
enum class EEnemyArchetype : uint8
{
    ScoutSkirmisher   UMETA(DisplayName = "Rakshasa Scout / Skirmisher"),
    HeavyMaceGuardian UMETA(DisplayName = "Heavy Mace Guardian"),
    BowHunter         UMETA(DisplayName = "Bow Hunter")
};

USTRUCT(BlueprintType)
struct RAMAYANA_API FEnemyArchetypeProfile
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    EEnemyArchetype Archetype = EEnemyArchetype::ScoutSkirmisher;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float MaxHealth = 80.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float MoveSpeed = 360.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float AttackRange = 185.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float AttackDamage = 14.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float TelegraphDuration = 0.45f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float AttackCooldown = 1.9f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    float RetreatHealthRatio = 0.18f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    bool bIsRanged = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    bool bCanDefend = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Archetype")
    ERamayanaTelegraphIntensity TelegraphIntensity = ERamayanaTelegraphIntensity::Standard;
};

UCLASS(Blueprintable)
class RAMAYANA_API AEnemyCharacterBase : public ARamayanaCharacterBase
{
    GENERATED_BODY()

public:
    AEnemyCharacterBase();

    UFUNCTION(BlueprintCallable, Category = "Enemy")
    void ApplyArchetypeProfile(EEnemyArchetype NewArchetype);

    UFUNCTION(BlueprintPure, Category = "Enemy")
    const FEnemyArchetypeProfile& GetArchetypeProfile() const { return ActiveProfile; }

    UFUNCTION(BlueprintPure, Category = "Enemy")
    EEnemyArchetype GetArchetype() const { return Archetype; }

    UFUNCTION(BlueprintCallable, Category = "Enemy|Combat")
    void ExecuteTelegraphedAttack(AActor* TargetActor);

    UFUNCTION(BlueprintPure, Category = "Enemy|Patrol")
    const TArray<FVector>& GetPatrolPoints() const { return PatrolPoints; }

    UFUNCTION(BlueprintPure, Category = "Enemy|Patrol")
    FVector GetHomeLocation() const { return HomeLocation; }

    /** Helper returning canonical default stats for the 3 vertical-slice archetypes. */
    static FEnemyArchetypeProfile MakeDefaultProfile(EEnemyArchetype InArchetype);

protected:
    virtual void BeginPlay() override;

    /** Hook for readable attack windup VFX/animation before hit frame. */
    UFUNCTION(BlueprintImplementableEvent, Category = "Enemy|Combat")
    void BP_OnTelegraphStarted(ERamayanaTelegraphIntensity Intensity, float Duration);

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
    EEnemyArchetype Archetype = EEnemyArchetype::ScoutSkirmisher;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
    FEnemyArchetypeProfile ActiveProfile;

    UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category = "Enemy|Patrol")
    TArray<FVector> PatrolPoints;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy|Combat")
    TSubclassOf<AArrowProjectile> ArrowProjectileClass;

    FVector HomeLocation = FVector::ZeroVector;
};
