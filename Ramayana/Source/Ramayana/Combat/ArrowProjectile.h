// Ramayana — The Divine Journey
// ArrowProjectile.h — Projectile arrow for Kodanda bow & Rakshasa bow hunter archetype.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Combat/CombatTypes.h"
#include "ArrowProjectile.generated.h"

class USphereComponent;
class UStaticMeshComponent;
class UProjectileMovementComponent;

UCLASS(Blueprintable)
class RAMAYANA_API AArrowProjectile : public AActor
{
    GENERATED_BODY()

public:
    AArrowProjectile();

    void InitializeArrow(const FRamayanaDamagePayload& InPayload, const FVector& LaunchDirection, float SpeedScale = 1.0f);

    UFUNCTION(BlueprintPure, Category = "Combat|Arrow")
    const FRamayanaDamagePayload& GetDamagePayload() const { return DamagePayload; }

    UFUNCTION(BlueprintCallable, Category = "Combat|Arrow")
    void SetArrowSpeed(float InSpeed);

protected:
    virtual void BeginPlay() override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<USphereComponent> CollisionComponent;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UStaticMeshComponent> ArrowMeshComponent;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UProjectileMovementComponent> ProjectileMovement;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Arrow")
    float BaseSpeed = 3800.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Arrow")
    float LifeSpanSeconds = 6.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Arrow")
    float StickDurationSeconds = 4.0f;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Arrow")
    FRamayanaDamagePayload DamagePayload;

    UPROPERTY(BlueprintReadOnly, Category = "Combat|Arrow")
    bool bHasImpacted = false;

    UFUNCTION()
    void OnProjectileHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
};
