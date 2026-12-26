// Ramayana — The Divine Journey
// RamayanaCharacterBase.h — Shared base for Rama, Lakshmana, and Rakshasa archetypes.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Combat/CombatTypes.h"
#include "RamayanaCharacterBase.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnRamayanaHealthChanged, float, CurrentHealth, float, MaxHealth);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnRamayanaStaminaChanged, float, CurrentStamina, float, MaxStamina);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamayanaCombatStateChanged, ERamayanaCombatState, NewState);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamayanaCombatFeedback, const FRamayanaCombatFeedbackEvent&, FeedbackEvent);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRamayanaDefeated, AActor*, DefeatedActor);

UCLASS(Abstract, Blueprintable)
class RAMAYANA_API ARamayanaCharacterBase : public ACharacter
{
    GENERATED_BODY()

public:
    ARamayanaCharacterBase();

    virtual void Tick(float DeltaSeconds) override;

    UFUNCTION(BlueprintCallable, Category = "Combat")
    virtual FRamayanaCombatFeedbackEvent ReceiveCombatDamage(const FRamayanaDamagePayload& Payload);

    UFUNCTION(BlueprintCallable, Category = "Stats")
    virtual void RestoreHealth(float Amount);

    UFUNCTION(BlueprintCallable, Category = "Stats")
    virtual void RestoreFullVitals();

    UFUNCTION(BlueprintCallable, Category = "Stats")
    virtual void ApplySavedVitals(float SavedHealth, float SavedStamina);

    UFUNCTION(BlueprintCallable, Category = "Stats")
    virtual bool ConsumeStamina(float Amount);

    UFUNCTION(BlueprintCallable, Category = "Combat")
    virtual void SetCombatState(ERamayanaCombatState NewState);

    UFUNCTION(BlueprintPure, Category = "Stats")
    float GetCurrentHealth() const { return CurrentHealth; }

    UFUNCTION(BlueprintPure, Category = "Stats")
    float GetMaxHealth() const { return MaxHealth; }

    UFUNCTION(BlueprintPure, Category = "Stats")
    float GetHealthRatio() const { return MaxHealth > 0.0f ? CurrentHealth / MaxHealth : 0.0f; }

    UFUNCTION(BlueprintPure, Category = "Stats")
    float GetCurrentStamina() const { return CurrentStamina; }

    UFUNCTION(BlueprintPure, Category = "Stats")
    float GetMaxStamina() const { return MaxStamina; }

    UFUNCTION(BlueprintPure, Category = "Stats")
    float GetStaminaRatio() const { return MaxStamina > 0.0f ? CurrentStamina / MaxStamina : 0.0f; }

    UFUNCTION(BlueprintPure, Category = "Combat")
    ERamayanaCombatState GetCombatState() const { return CombatState; }

    UFUNCTION(BlueprintPure, Category = "Combat")
    bool IsAlive() const { return CombatState != ERamayanaCombatState::Defeated && CurrentHealth > 0.0f; }

    UFUNCTION(BlueprintPure, Category = "Combat")
    bool IsGuarding() const { return CombatState == ERamayanaCombatState::Guarding || CombatState == ERamayanaCombatState::ParryWindow; }

    UFUNCTION(BlueprintPure, Category = "Combat")
    bool IsInParryWindow() const { return CombatState == ERamayanaCombatState::ParryWindow; }

    UFUNCTION(BlueprintPure, Category = "Combat")
    FName GetFactionTag() const { return FactionTag; }

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamayanaHealthChanged OnHealthChanged;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamayanaStaminaChanged OnStaminaChanged;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamayanaCombatStateChanged OnCombatStateChanged;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamayanaCombatFeedback OnCombatFeedback;

    UPROPERTY(BlueprintAssignable, Category = "Events")
    FOnRamayanaDefeated OnDefeated;

protected:
    virtual void BeginPlay() override;
    virtual void HandleDefeated();
    virtual void UpdateStaminaRegen(float DeltaSeconds);
    virtual bool IsAttackFromFront(const FVector& HitDirection) const;

    /** Blueprint hook for respectful VFX/SFX (bronze spark, dust puff, chime). */
    UFUNCTION(BlueprintImplementableEvent, Category = "Combat|Feedback")
    void BP_OnCombatFeedback(const FRamayanaCombatFeedbackEvent& FeedbackEvent);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    FName FactionTag = TEXT("Neutral");

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float MaxHealth = 100.0f;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Stats")
    float CurrentHealth = 100.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float MaxStamina = 100.0f;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Stats")
    float CurrentStamina = 100.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float StaminaRegenRate = 22.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Stats")
    float StaminaRegenDelay = 0.85f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat")
    float GuardDamageMultiplier = 0.25f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat")
    float ParryWindowDuration = 0.22f;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Combat")
    ERamayanaCombatState CombatState = ERamayanaCombatState::Idle;

    float TimeSinceLastStaminaSpend = 0.0f;
    float StaggerTimeRemaining = 0.0f;
    float ParryTimeRemaining = 0.0f;
};
