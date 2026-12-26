// Ramayana — The Divine Journey
// RamaPlayerCharacter.cpp — Playable Rama implementation.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Characters/RamaPlayerCharacter.h"
#include "Combat/ArrowProjectile.h"
#include "Inventory/InventoryComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "CollisionQueryParams.h"
#include "Components/SkeletalMeshComponent.h"
#include "Ramayana.h"

ARamaPlayerCharacter::ARamaPlayerCharacter()
{
    FactionTag = TEXT("Ayodhya");
    MaxHealth = 120.0f;
    MaxStamina = 100.0f;

    CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
    CameraBoom->SetupAttachment(RootComponent);
    CameraBoom->TargetArmLength = DefaultBoomLength;
    CameraBoom->SocketOffset = DefaultSocketOffset;
    CameraBoom->bUsePawnControlRotation = true;
    CameraBoom->bEnableCameraLag = true;
    CameraBoom->CameraLagSpeed = 10.0f;

    FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
    FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
    FollowCamera->bUsePawnControlRotation = false;
    FollowCamera->FieldOfView = DefaultFOV;

    InventoryComponent = CreateDefaultSubobject<UInventoryComponent>(TEXT("InventoryComponent"));

    if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
    {
        MoveComp->MaxWalkSpeed = WalkSpeed;
        MoveComp->JumpZVelocity = 520.0f;
        MoveComp->AirControl = 0.35f;
    }

    ArrowProjectileClass = AArrowProjectile::StaticClass();
}

void ARamaPlayerCharacter::BeginPlay()
{
    Super::BeginPlay();

    if (APlayerController* PC = Cast<APlayerController>(GetController()))
    {
        if (ULocalPlayer* LP = PC->GetLocalPlayer())
        {
            if (UEnhancedInputLocalPlayerSubsystem* InputSys = LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
            {
                if (DefaultMappingContext)
                {
                    InputSys->AddMappingContext(DefaultMappingContext, 0);
                }
            }
        }
    }

    // Seed vertical slice starting gear if empty
    if (InventoryComponent && InventoryComponent->GetItemQuantity(TEXT("ITEM_KODANDA_BOW")) <= 0)
    {
        InventoryComponent->AddItem(TEXT("ITEM_KODANDA_BOW"), 1);
        InventoryComponent->AddItem(TEXT("ITEM_WOOD_ARROWS"), 24);
        InventoryComponent->AddItem(TEXT("ITEM_HERB_BALM"), 2);
    }
}

void ARamaPlayerCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    Super::SetupPlayerInputComponent(PlayerInputComponent);

    if (UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent))
    {
        if (MoveAction)       EnhancedInput->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ARamaPlayerCharacter::HandleMoveInput);
        if (LookAction)       EnhancedInput->BindAction(LookAction, ETriggerEvent::Triggered, this, &ARamaPlayerCharacter::HandleLookInput);
        if (JumpAction)
        {
            EnhancedInput->BindAction(JumpAction, ETriggerEvent::Started, this, &ACharacter::Jump);
            EnhancedInput->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
        }
        if (SprintAction)
        {
            EnhancedInput->BindAction(SprintAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::StartSprint);
            EnhancedInput->BindAction(SprintAction, ETriggerEvent::Completed, this, &ARamaPlayerCharacter::StopSprint);
        }
        if (DodgeAction)      EnhancedInput->BindAction(DodgeAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::TriggerDodge);
        if (AimAction)
        {
            EnhancedInput->BindAction(AimAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::StartAim);
            EnhancedInput->BindAction(AimAction, ETriggerEvent::Completed, this, &ARamaPlayerCharacter::StopAim);
        }
        if (FireAction)       EnhancedInput->BindAction(FireAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::TriggerFireArrow);
        if (LightMeleeAction) EnhancedInput->BindAction(LightMeleeAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::TriggerLightMelee);
        if (HeavyMeleeAction) EnhancedInput->BindAction(HeavyMeleeAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::TriggerHeavyMelee);
        if (GuardAction)
        {
            EnhancedInput->BindAction(GuardAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::StartGuard);
            EnhancedInput->BindAction(GuardAction, ETriggerEvent::Completed, this, &ARamaPlayerCharacter::StopGuard);
        }
        if (ParryAction)      EnhancedInput->BindAction(ParryAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::TriggerParry);
        if (InteractAction)   EnhancedInput->BindAction(InteractAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::TriggerInteract);
        if (LockOnAction)     EnhancedInput->BindAction(LockOnAction, ETriggerEvent::Started, this, &ARamaPlayerCharacter::ToggleLockOn);
    }
    else
    {
        UE_LOG(LogRamayana, Warning, TEXT("RamaPlayerCharacter: EnhancedInputComponent not active; touch HUD hooks remain available."));
    }
}

void ARamaPlayerCharacter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);

    UpdateActionTimers(DeltaSeconds);
    UpdateCameraFraming(DeltaSeconds);
    UpdateLockOn(DeltaSeconds);
    UpdateInteractableScan(DeltaSeconds);
}

void ARamaPlayerCharacter::UpdateActionTimers(float DeltaSeconds)
{
    if (FireCooldownRemaining > 0.0f)
    {
        FireCooldownRemaining = FMath::Max(0.0f, FireCooldownRemaining - DeltaSeconds);
    }

    if (CombatState == ERamayanaCombatState::Dodging)
    {
        DodgeTimeRemaining -= DeltaSeconds;
        if (DodgeTimeRemaining <= 0.0f)
        {
            SetCombatState(bGuardHeld ? ERamayanaCombatState::Guarding : ERamayanaCombatState::Idle);
        }
    }
    else if (CombatState == ERamayanaCombatState::Attacking)
    {
        AttackTimeRemaining -= DeltaSeconds;
        if (AttackTimeRemaining <= 0.0f)
        {
            SetCombatState(bGuardHeld ? ERamayanaCombatState::Guarding : ERamayanaCombatState::Idle);
        }
    }

    if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
    {
        if (bIsAiming)
        {
            MoveComp->MaxWalkSpeed = AimWalkSpeed;
            MoveComp->bOrientRotationToMovement = false;
        }
        else if (bIsSprinting && CurrentStamina > 5.0f && GetVelocity().Size2D() > 10.0)
        {
            MoveComp->MaxWalkSpeed = SprintSpeed;
            MoveComp->bOrientRotationToMovement = !LockedTarget.IsValid();
            ConsumeStamina(12.0f * DeltaSeconds);
        }
        else
        {
            MoveComp->MaxWalkSpeed = WalkSpeed;
            MoveComp->bOrientRotationToMovement = !LockedTarget.IsValid();
        }
    }
}

void ARamaPlayerCharacter::UpdateCameraFraming(float DeltaSeconds)
{
    if (!CameraBoom || !FollowCamera)
    {
        return;
    }

    CameraBoom->bEnableCameraLag = !bReducedMotion;
    const float Alpha = bReducedMotion ? 1.0f : FMath::Clamp(DeltaSeconds * CameraLerpSpeed, 0.0f, 1.0f);

    const float TargetArm = bIsAiming ? AimBoomLength : DefaultBoomLength;
    const FVector TargetOffset = bIsAiming ? AimSocketOffset : DefaultSocketOffset;
    const float TargetFOV = bIsAiming ? AimFOV : DefaultFOV;

    CameraBoom->TargetArmLength = FMath::Lerp(CameraBoom->TargetArmLength, TargetArm, Alpha);
    CameraBoom->SocketOffset = FMath::Lerp(CameraBoom->SocketOffset, TargetOffset, Alpha);
    FollowCamera->SetFieldOfView(FMath::Lerp(FollowCamera->FieldOfView, TargetFOV, Alpha));
}

void ARamaPlayerCharacter::UpdateLockOn(float DeltaSeconds)
{
    if (!LockedTarget.IsValid())
    {
        return;
    }

    const ARamayanaCharacterBase* TargetChar = Cast<ARamayanaCharacterBase>(LockedTarget.Get());
    const double Distance = FVector::Dist(GetActorLocation(), LockedTarget->GetActorLocation());
    if ((TargetChar && !TargetChar->IsAlive()) || Distance > LockOnMaxDistance * 1.25f)
    {
        ClearLockOn();
        return;
    }

    const FVector ToTarget = (LockedTarget->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
    const FRotator DesiredRot = ToTarget.Rotation();
    const FRotator NewRot = FMath::RInterpTo(GetActorRotation(), FRotator(0.0, DesiredRot.Yaw, 0.0), DeltaSeconds, 10.0f);
    SetActorRotation(NewRot);

    if (Controller && !bIsAiming)
    {
        const FRotator CamLook = (LockedTarget->GetActorLocation() + FVector(0.0, 0.0, 45.0) - FollowCamera->GetComponentLocation()).Rotation();
        const FRotator Smoothed = FMath::RInterpTo(Controller->GetControlRotation(), FRotator(FMath::Clamp(CamLook.Pitch, -25.0, 15.0), CamLook.Yaw, 0.0), DeltaSeconds, 6.0f);
        Controller->SetControlRotation(Smoothed);
    }
}

void ARamaPlayerCharacter::UpdateInteractableScan(float DeltaSeconds)
{
    InteractScanAccumulator += DeltaSeconds;
    if (InteractScanAccumulator < 0.2f)
    {
        return;
    }
    InteractScanAccumulator = 0.0f;

    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }

    TArray<FOverlapResult> Overlaps;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(RamaInteractScan), false, this);
    const bool bHit = World->OverlapMultiByChannel(
        Overlaps,
        GetActorLocation(),
        FQuat::Identity,
        ECC_WorldDynamic,
        FCollisionShape::MakeSphere(InteractRadius),
        Params
    );

    AActor* Closest = nullptr;
    double BestDistSq = TNumericLimits<double>::Max();
    if (bHit)
    {
        for (const FOverlapResult& Res : Overlaps)
        {
            AActor* Candidate = Res.GetActor();
            if (!Candidate || !Candidate->ActorHasTag(TEXT("Interactable")))
            {
                continue;
            }
            const double DistSq = FVector::DistSquared(GetActorLocation(), Candidate->GetActorLocation());
            if (DistSq < BestDistSq)
            {
                BestDistSq = DistSq;
                Closest = Candidate;
            }
        }
    }

    if (NearbyInteractable.Get() != Closest)
    {
        NearbyInteractable = Closest;
        OnInteractionAvailable.Broadcast(Closest);
    }
}

void ARamaPlayerCharacter::HandleMoveInput(const FInputActionValue& Value)
{
    ApplyMovementInput(Value.Get<FVector2D>());
}

void ARamaPlayerCharacter::HandleLookInput(const FInputActionValue& Value)
{
    ApplyLookInput(Value.Get<FVector2D>());
}

void ARamaPlayerCharacter::TouchMove(const FVector2D& MoveAxis)
{
    ApplyMovementInput(MoveAxis.ClampAxes(-1.0, 1.0));
}

void ARamaPlayerCharacter::TouchLook(const FVector2D& LookDelta)
{
    ApplyLookInput(LookDelta);
}

void ARamaPlayerCharacter::ApplyMovementInput(const FVector2D& MoveAxis)
{
    if (!Controller || !IsAlive() || MoveAxis.IsNearlyZero())
    {
        return;
    }

    const FRotator YawRot(0.0, Controller->GetControlRotation().Yaw, 0.0);
    const FVector ForwardDir = FRotationMatrix(YawRot).GetUnitAxis(EAxis::X);
    const FVector RightDir = FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y);

    AddMovementInput(ForwardDir, MoveAxis.Y);
    AddMovementInput(RightDir, MoveAxis.X);
}

void ARamaPlayerCharacter::ApplyLookInput(const FVector2D& LookAxis)
{
    if (!Controller || LookAxis.IsNearlyZero())
    {
        return;
    }

    AddControllerYawInput(LookAxis.X * LookSensitivity);
    AddControllerPitchInput(LookAxis.Y * LookSensitivity);
}

void ARamaPlayerCharacter::StartSprint() { bIsSprinting = true; }
void ARamaPlayerCharacter::StopSprint()  { bIsSprinting = false; }

void ARamaPlayerCharacter::TriggerDodge()
{
    if (!IsAlive() || CombatState == ERamayanaCombatState::Dodging || CombatState == ERamayanaCombatState::Staggered)
    {
        return;
    }
    if (!ConsumeStamina(DodgeStaminaCost))
    {
        return;
    }

    DodgeTimeRemaining = DodgeDuration;
    SetCombatState(ERamayanaCombatState::Dodging);

    const FVector MoveDir = GetLastMovementInputVector().IsNearlyZero()
        ? -GetActorForwardVector()
        : GetLastMovementInputVector().GetSafeNormal2D();
    LaunchCharacter(MoveDir * DodgeImpulseStrength, true, false);
}

void ARamaPlayerCharacter::StartAim()
{
    if (!IsAlive())
    {
        return;
    }
    bIsAiming = true;
    OnAimStateChanged.Broadcast(true);
}

void ARamaPlayerCharacter::StopAim()
{
    bIsAiming = false;
    OnAimStateChanged.Broadcast(false);
}

void ARamaPlayerCharacter::TriggerFireArrow()
{
    if (!IsAlive() || FireCooldownRemaining > 0.0f || CombatState == ERamayanaCombatState::Staggered)
    {
        return;
    }
    if (InventoryComponent && !InventoryComponent->ConsumeItem(TEXT("ITEM_WOOD_ARROWS"), 1))
    {
        UE_LOG(LogRamayanaCombat, Log, TEXT("Out of arrows — refill at hermitage camp."));
        return;
    }

    UWorld* World = GetWorld();
    if (!World || !ArrowProjectileClass)
    {
        return;
    }

    FireCooldownRemaining = FireCooldown;

    const FVector SpawnLoc = (GetMesh() && GetMesh()->DoesSocketExist(BowMuzzleSocketName))
        ? GetMesh()->GetSocketLocation(BowMuzzleSocketName)
        : GetActorLocation() + GetActorForwardVector() * 65.0 + FVector(0.0, 0.0, 52.0);

    FVector AimDir = FollowCamera ? FollowCamera->GetForwardVector() : GetActorForwardVector();
    if (LockedTarget.IsValid() && !bIsAiming)
    {
        AimDir = (LockedTarget->GetActorLocation() + FVector(0.0, 0.0, 40.0) - SpawnLoc).GetSafeNormal();
    }

    FActorSpawnParameters SpawnParams;
    SpawnParams.Owner = this;
    SpawnParams.Instigator = this;
    SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

    AArrowProjectile* Arrow = World->SpawnActor<AArrowProjectile>(ArrowProjectileClass, SpawnLoc, AimDir.Rotation(), SpawnParams);
    if (Arrow)
    {
        FRamayanaDamagePayload Payload;
        Payload.BaseDamage = bIsAiming ? ArrowDamage * 1.25f : ArrowDamage;
        Payload.AttackType = bIsAiming ? ERamayanaAttackType::ChargedBow : ERamayanaAttackType::Arrow;
        Payload.InstigatorActor = this;
        Payload.KnockbackStrength = 160.0f;
        Arrow->InitializeArrow(Payload, AimDir, bIsAiming ? 1.25f : 1.0f);
    }
}

void ARamaPlayerCharacter::TriggerLightMelee()
{
    if (bIsAiming)
    {
        TriggerFireArrow();
        return;
    }
    if (!IsAlive() || CombatState == ERamayanaCombatState::Attacking || CombatState == ERamayanaCombatState::Staggered)
    {
        return;
    }
    if (!ConsumeStamina(LightMeleeStaminaCost))
    {
        return;
    }

    AttackTimeRemaining = 0.34f;
    SetCombatState(ERamayanaCombatState::Attacking);
    PerformMeleeTrace(LightMeleeDamage, 0.25f, MeleeRange, ERamayanaAttackType::LightMelee, false);
}

void ARamaPlayerCharacter::TriggerHeavyMelee()
{
    if (!IsAlive() || CombatState == ERamayanaCombatState::Attacking || CombatState == ERamayanaCombatState::Staggered)
    {
        return;
    }
    if (!ConsumeStamina(HeavyMeleeStaminaCost))
    {
        return;
    }

    AttackTimeRemaining = 0.58f;
    SetCombatState(ERamayanaCombatState::Attacking);
    PerformMeleeTrace(HeavyMeleeDamage, 0.65f, MeleeRange + 35.0f, ERamayanaAttackType::HeavyMelee, true);
}

void ARamaPlayerCharacter::PerformMeleeTrace(float Damage, float Stagger, float Range, ERamayanaAttackType Type, bool bHeavy)
{
    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }

    const FVector Start = GetActorLocation() + FVector(0.0, 0.0, 35.0);
    const FVector End = Start + GetActorForwardVector() * Range;

    TArray<FHitResult> Hits;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(RamaMeleeSweep), false, this);
    const bool bHit = World->SweepMultiByChannel(
        Hits,
        Start,
        End,
        FQuat::Identity,
        ECC_Pawn,
        FCollisionShape::MakeSphere(bHeavy ? 75.0f : 55.0f),
        Params
    );

    if (!bHit)
    {
        return;
    }

    TSet<AActor*> ProcessedActors;
    for (const FHitResult& Hit : Hits)
    {
        AActor* HitActor = Hit.GetActor();
        if (!HitActor || ProcessedActors.Contains(HitActor))
        {
            continue;
        }
        ProcessedActors.Add(HitActor);

        if (ARamayanaCharacterBase* Enemy = Cast<ARamayanaCharacterBase>(HitActor))
        {
            if (Enemy == this || !Enemy->IsAlive() || (FactionTag != TEXT("Neutral") && Enemy->GetFactionTag() == FactionTag))
            {
                continue;
            }
            FRamayanaDamagePayload Payload;
            Payload.BaseDamage = Damage;
            Payload.StaggerDuration = Stagger;
            Payload.AttackType = Type;
            Payload.TelegraphIntensity = bHeavy ? ERamayanaTelegraphIntensity::Heavy : ERamayanaTelegraphIntensity::Standard;
            Payload.KnockbackStrength = bHeavy ? 360.0f : 180.0f;
            Payload.ImpactLocation = Hit.ImpactPoint;
            Payload.HitDirection = GetActorForwardVector();
            Payload.InstigatorActor = this;
            Enemy->ReceiveCombatDamage(Payload);
        }
    }
}

void ARamaPlayerCharacter::StartGuard()
{
    if (!IsAlive() || CombatState == ERamayanaCombatState::Staggered)
    {
        return;
    }
    bGuardHeld = true;
    SetCombatState(ERamayanaCombatState::ParryWindow);
}

void ARamaPlayerCharacter::StopGuard()
{
    bGuardHeld = false;
    if (CombatState == ERamayanaCombatState::Guarding || CombatState == ERamayanaCombatState::ParryWindow)
    {
        SetCombatState(ERamayanaCombatState::Idle);
    }
}

void ARamaPlayerCharacter::TriggerParry()
{
    if (!IsAlive() || CombatState == ERamayanaCombatState::Staggered)
    {
        return;
    }
    SetCombatState(ERamayanaCombatState::ParryWindow);
}

void ARamaPlayerCharacter::TriggerInteract()
{
    if (AActor* Target = NearbyInteractable.Get())
    {
        UE_LOG(LogRamayana, Log, TEXT("Interacting with %s"), *Target->GetName());
        OnInteractTriggered.Broadcast(Target);
    }
}

void ARamaPlayerCharacter::ToggleLockOn()
{
    if (LockedTarget.IsValid())
    {
        ClearLockOn();
        return;
    }

    if (AActor* Best = FindBestLockOnTarget())
    {
        LockedTarget = Best;
        OnLockTargetChanged.Broadcast(Best);
    }
}

void ARamaPlayerCharacter::ClearLockOn()
{
    LockedTarget = nullptr;
    OnLockTargetChanged.Broadcast(nullptr);
}

AActor* ARamaPlayerCharacter::FindBestLockOnTarget() const
{
    UWorld* World = GetWorld();
    if (!World)
    {
        return nullptr;
    }

    TArray<AActor*> Candidates;
    UGameplayStatics::GetAllActorsOfClass(World, ARamayanaCharacterBase::StaticClass(), Candidates);

    AActor* Best = nullptr;
    double BestScore = TNumericLimits<double>::Max();
    const FVector Forward = FollowCamera ? FollowCamera->GetForwardVector() : GetActorForwardVector();

    for (AActor* Candidate : Candidates)
    {
        ARamayanaCharacterBase* Char = Cast<ARamayanaCharacterBase>(Candidate);
        if (!Char || Char == this || !Char->IsAlive() || Char->GetFactionTag() == FactionTag)
        {
            continue;
        }
        const double Dist = FVector::Dist(GetActorLocation(), Char->GetActorLocation());
        if (Dist > LockOnMaxDistance)
        {
            continue;
        }
        const FVector Dir = (Char->GetActorLocation() - GetActorLocation()).GetSafeNormal();
        const double Dot = FVector::DotProduct(Forward, Dir);
        if (Dot < 0.25)
        {
            continue;
        }
        const double Score = Dist * (2.0 - Dot);
        if (Score < BestScore)
        {
            BestScore = Score;
            Best = Char;
        }
    }
    return Best;
}

void ARamaPlayerCharacter::SetLookSensitivity(float NewSensitivity)
{
    LookSensitivity = FMath::Clamp(NewSensitivity, 0.2f, 3.0f);
}

void ARamaPlayerCharacter::SetReducedMotion(bool bEnable)
{
    bReducedMotion = bEnable;
}

void ARamaPlayerCharacter::ResetToTransform(const FTransform& NewTransform)
{
    SetActorTransform(NewTransform, false, nullptr, ETeleportType::ResetPhysics);
    RestoreFullVitals();
    ClearLockOn();
    bIsAiming = false;
    bGuardHeld = false;
}

void ARamaPlayerCharacter::HandleDefeated()
{
    StopAim();
    ClearLockOn();
    Super::HandleDefeated();
}
