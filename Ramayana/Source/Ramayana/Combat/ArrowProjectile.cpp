// Ramayana — The Divine Journey
// ArrowProjectile.cpp — Respectful, deterministic projectile hit & damage routing.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Combat/ArrowProjectile.h"
#include "Characters/RamayanaCharacterBase.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Ramayana.h"

AArrowProjectile::AArrowProjectile()
{
    PrimaryActorTick.bCanEverTick = false;

    CollisionComponent = CreateDefaultSubobject<USphereComponent>(TEXT("CollisionComponent"));
    CollisionComponent->InitSphereRadius(6.0f);
    CollisionComponent->SetCollisionProfileName(TEXT("Projectile"));
    CollisionComponent->SetNotifyRigidBodyCollision(true);
    RootComponent = CollisionComponent;

    ArrowMeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ArrowMeshComponent"));
    ArrowMeshComponent->SetupAttachment(RootComponent);
    ArrowMeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);

    ProjectileMovement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("ProjectileMovement"));
    ProjectileMovement->UpdatedComponent = CollisionComponent;
    ProjectileMovement->InitialSpeed = BaseSpeed;
    ProjectileMovement->MaxSpeed = BaseSpeed * 1.5f;
    ProjectileMovement->bRotationFollowsVelocity = true;
    ProjectileMovement->bShouldBounce = false;
    ProjectileMovement->ProjectileGravityScale = 0.25f;

    InitialLifeSpan = LifeSpanSeconds;
}

void AArrowProjectile::BeginPlay()
{
    Super::BeginPlay();

    if (CollisionComponent)
    {
        CollisionComponent->OnComponentHit.AddDynamic(this, &AArrowProjectile::OnProjectileHit);
        if (AActor* OwnerActor = GetOwner())
        {
            CollisionComponent->IgnoreActorWhenMoving(OwnerActor, true);
        }
    }
}

void AArrowProjectile::InitializeArrow(const FRamayanaDamagePayload& InPayload, const FVector& LaunchDirection, float SpeedScale)
{
    DamagePayload = InPayload;
    DamagePayload.AttackType = (SpeedScale > 1.15f) ? ERamayanaAttackType::ChargedBow : ERamayanaAttackType::Arrow;
    DamagePayload.HitDirection = LaunchDirection.GetSafeNormal();

    const float FinalSpeed = BaseSpeed * FMath::Clamp(SpeedScale, 0.5f, 1.5f);
    if (ProjectileMovement)
    {
        ProjectileMovement->InitialSpeed = FinalSpeed;
        ProjectileMovement->MaxSpeed = FMath::Max(ProjectileMovement->MaxSpeed, FinalSpeed);
        ProjectileMovement->Velocity = DamagePayload.HitDirection * FinalSpeed;
    }

    if (AActor* InstigatorRef = DamagePayload.InstigatorActor.Get())
    {
        SetOwner(InstigatorRef);
        if (CollisionComponent)
        {
            CollisionComponent->IgnoreActorWhenMoving(InstigatorRef, true);
        }
    }
}

void AArrowProjectile::SetArrowSpeed(float InSpeed)
{
    BaseSpeed = FMath::Max(500.0f, InSpeed);
    if (ProjectileMovement)
    {
        ProjectileMovement->InitialSpeed = BaseSpeed;
        ProjectileMovement->MaxSpeed = BaseSpeed * 1.5f;
    }
}

void AArrowProjectile::OnProjectileHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
    if (bHasImpacted || !OtherActor || OtherActor == this || OtherActor == GetOwner())
    {
        return;
    }

    bHasImpacted = true;

    DamagePayload.ImpactLocation = Hit.ImpactPoint;
    if (ARamayanaCharacterBase* HitCharacter = Cast<ARamayanaCharacterBase>(OtherActor))
    {
        const FRamayanaCombatFeedbackEvent Feedback = HitCharacter->ReceiveCombatDamage(DamagePayload);
        UE_LOG(LogRamayanaCombat, Verbose, TEXT("Arrow hit %s -> result=%d dmg=%.1f"),
            *HitCharacter->GetName(),
            static_cast<int32>(Feedback.Result),
            Feedback.AppliedDamage);

        Destroy();
        return;
    }

    // World geometry impact: settle respectfully into surface for brief duration
    if (ProjectileMovement)
    {
        ProjectileMovement->StopMovementImmediately();
        ProjectileMovement->Deactivate();
    }
    if (CollisionComponent)
    {
        CollisionComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
    if (OtherComp)
    {
        AttachToComponent(OtherComp, FAttachmentTransformRules::KeepWorldTransform);
    }
    SetLifeSpan(StickDurationSeconds);
}
