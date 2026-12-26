// Ramayana — The Divine Journey
// RamaPlayerCharacter.h — Playable Rama hero controller character (Mobile + Gamepad + KBM).
// Supports walk/sprint/jump/dodge, stamina, smooth accel/decel, camera-relative input,
// shoulder aim camera, target lock, Kodanda bow aiming + arrow firing, light/heavy melee,
// guard & parry timing window, hit reactions, reduced motion flag, and touch input hooks.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Characters/RamayanaCharacterBase.h"
#include "InputActionValue.h"
#include "RamaPlayerCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UInventoryComponent;
class AArrowProjectile;
class UInputMappingContext;
class UInputAction;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamaAimStateChanged, bool, bIsAiming);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamaLockTargetChanged, AActor*, LockedTarget);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamaInteractionAvailable, AActor*, InteractableActor);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamaInteractTriggered, AActor*, InteractableActor);

UCLASS(Blueprintable)
class RAMAYANA_API ARamaPlayerCharacter : public ARamayanaCharacterBase
{
    GENERATED_BODY()

public:
    ARamaPlayerCharacter();

    virtual void Tick(float DeltaSeconds) override;
    virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

    // --- Touch / HUD direct hooks ---
    UFUNCTION(BlueprintCallable, Category = "Input|Touch")
    void TouchMove(const FVector2D& MoveAxis);

    UFUNCTION(BlueprintCallable, Category = "Input|Touch")
    void TouchLook(const FVector2D& LookDelta);

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void StartSprint();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void StopSprint();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void TriggerDodge();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void StartAim();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void StopAim();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void TriggerFireArrow();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void TriggerLightMelee();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void TriggerHeavyMelee();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void StartGuard();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void StopGuard();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void TriggerParry();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void TriggerInteract();

    UFUNCTION(BlueprintCallable, Category = "Input|Actions")
    void ToggleLockOn();

    // --- Settings / Accessibility ---
    UFUNCTION(BlueprintCallable, Category = "Settings")
    void SetLookSensitivity(float NewSensitivity);

    UFUNCTION(BlueprintCallable, Category = "Settings")
    void SetReducedMotion(bool bEnable);

    UFUNCTION(BlueprintPure, Category = "Settings")
    bool IsReducedMotionEnabled() const { return bReducedMotion; }

    UFUNCTION(BlueprintPure, Category = "Combat|State")
    bool IsAiming() const { return bIsAiming; }

    UFUNCTION(BlueprintPure, Category = "Combat|State")
    AActor* GetLockedTarget() const { return LockedTarget.Get(); }

    UFUNCTION(BlueprintPure, Category = "Inventory")
    UInventoryComponent* GetInventoryComponent() const { return InventoryComponent; }

    UFUNCTION(BlueprintCallable, Category = "Checkpoint")
    void ResetToTransform(const FTransform& NewTransform);

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamaAimStateChanged OnAimStateChanged;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamaLockTargetChanged OnLockTargetChanged;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamaInteractionAvailable OnInteractionAvailable;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamaInteractTriggered OnInteractTriggered;

protected:
    virtual void BeginPlay() override;
    virtual void HandleDefeated() override;

    // EnhancedInput callbacks
    void HandleMoveInput(const FInputActionValue& Value);
    void HandleLookInput(const FInputActionValue& Value);

    // Core helpers
    void ApplyMovementInput(const FVector2D& MoveAxis);
    void ApplyLookInput(const FVector2D& LookAxis);
    void UpdateCameraFraming(float DeltaSeconds);
    void UpdateLockOn(float DeltaSeconds);
    void UpdateActionTimers(float DeltaSeconds);
    void UpdateInteractableScan(float DeltaSeconds);
    void PerformMeleeTrace(float Damage, float Stagger, float Range, ERamayanaAttackType Type, bool bHeavy);
    AActor* FindBestLockOnTarget() const;
    void ClearLockOn();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
    TObjectPtr<USpringArmComponent> CameraBoom;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
    TObjectPtr<UCameraComponent> FollowCamera;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Inventory")
    TObjectPtr<UInventoryComponent> InventoryComponent;

    // EnhancedInput assets (assign in BP_RamaPlayer in Unreal Editor)
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputMappingContext> DefaultMappingContext;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> MoveAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> LookAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> JumpAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> SprintAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> DodgeAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> AimAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> FireAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> LightMeleeAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> HeavyMeleeAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> GuardAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> ParryAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> InteractAction;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input|Enhanced")
    TObjectPtr<UInputAction> LockOnAction;

    // Movement & camera tuning
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Movement")
    float WalkSpeed = 420.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Movement")
    float SprintSpeed = 680.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Movement")
    float AimWalkSpeed = 290.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Movement")
    float DodgeStaminaCost = 22.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Movement")
    float DodgeDuration = 0.36f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Movement")
    float DodgeImpulseStrength = 620.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    float DefaultBoomLength = 340.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    float AimBoomLength = 185.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    FVector DefaultSocketOffset = FVector(0.0, 52.0, 55.0);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    FVector AimSocketOffset = FVector(0.0, 68.0, 62.0);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    float DefaultFOV = 78.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    float AimFOV = 56.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Camera")
    float CameraLerpSpeed = 9.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Settings")
    float LookSensitivity = 1.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Settings")
    bool bReducedMotion = false;

    // Combat tuning
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Bow")
    TSubclassOf<AArrowProjectile> ArrowProjectileClass;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Bow")
    FName BowMuzzleSocketName = TEXT("BowMuzzle");

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Bow")
    float ArrowDamage = 26.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Bow")
    float FireCooldown = 0.55f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Melee")
    float LightMeleeDamage = 18.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Melee")
    float HeavyMeleeDamage = 34.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Melee")
    float LightMeleeStaminaCost = 10.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Melee")
    float HeavyMeleeStaminaCost = 22.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Melee")
    float MeleeRange = 195.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|LockOn")
    float LockOnMaxDistance = 1600.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Interaction")
    float InteractRadius = 240.0f;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Combat|State")
    bool bIsSprinting = false;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Combat|State")
    bool bIsAiming = false;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Combat|State")
    bool bGuardHeld = false;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Combat|State")
    TWeakObjectPtr<AActor> LockedTarget;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Interaction")
    TWeakObjectPtr<AActor> NearbyInteractable;

    float DodgeTimeRemaining = 0.0f;
    float AttackTimeRemaining = 0.0f;
    float FireCooldownRemaining = 0.0f;
    float InteractScanAccumulator = 0.0f;
};
