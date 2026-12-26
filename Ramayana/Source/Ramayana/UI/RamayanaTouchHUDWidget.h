// Ramayana — The Divine Journey
// RamayanaTouchHUDWidget.h — Landscape mobile UMG C++ HUD base.
// Defines left joystick, right combat/action cluster (attack/aim/dodge/jump/interact/context),
// top health/stamina/quest/minimap hooks, safe-area inset handling, customizable button scale/pos,
// skip-cinematic trigger, and settings hooks (LOW/MEDIUM/HIGH, sensitivity, volume, text size, reduced motion).
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Save/RamayanaSaveGame.h"
#include "RamayanaTouchHUDWidget.generated.h"

class USafeZone;
class UCanvasPanel;
class UProgressBar;
class UTextBlock;
class UButton;
class UImage;
class ARamaPlayerCharacter;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnHUDButtonEvent);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnHUDGraphicsTierSelected, ERamayanaGraphicsTier, SelectedTier);

UCLASS(Abstract, Blueprintable)
class RAMAYANA_API URamayanaTouchHUDWidget : public UUserWidget
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "HUD")
    void BindToPlayerCharacter(ARamaPlayerCharacter* PlayerChar);

    UFUNCTION(BlueprintCallable, Category = "HUD|Controls")
    void SendVirtualJoystickInput(const FVector2D& NormalizedAxis);

    UFUNCTION(BlueprintCallable, Category = "HUD|Controls")
    void SendTouchLookDelta(const FVector2D& Delta);

    UFUNCTION(BlueprintCallable, Category = "HUD|Layout")
    void SetGlobalButtonScale(float NewScale);

    UFUNCTION(BlueprintCallable, Category = "HUD|Layout")
    void SetButtonOffset(FName ButtonId, const FVector2D& Offset);

    UFUNCTION(BlueprintCallable, Category = "HUD|Layout")
    void ApplyTouchLayout(const FRamayanaTouchControlLayout& Layout);

    UFUNCTION(BlueprintCallable, Category = "HUD|Cinematic")
    void SetSkipCinematicVisible(bool bVisible);

    UFUNCTION(BlueprintCallable, Category = "HUD|Cinematic")
    void OnSkipCinematicPressed();

    // --- Settings Hooks ---
    UFUNCTION(BlueprintCallable, Category = "HUD|Settings")
    void ApplyGraphicsTierSetting(ERamayanaGraphicsTier Tier);

    UFUNCTION(BlueprintCallable, Category = "HUD|Settings")
    void ApplyLookSensitivitySetting(float Sensitivity);

    UFUNCTION(BlueprintCallable, Category = "HUD|Settings")
    void ApplyVolumeSettings(float MasterVol, float MusicVol, float SFXVol);

    UFUNCTION(BlueprintCallable, Category = "HUD|Settings")
    void ApplyTextSizeSetting(float TextScale);

    UFUNCTION(BlueprintCallable, Category = "HUD|Settings")
    void ApplyReducedMotionSetting(bool bReducedMotion);

    UFUNCTION(BlueprintCallable, Category = "HUD|Settings")
    void ApplyLanguageSetting(const FString& LocaleCode);

    // --- Context / Quest / Vitals ---
    UFUNCTION(BlueprintCallable, Category = "HUD|Update")
    void RefreshQuestBanner(const FText& QuestTitle, const FText& ObjectiveText);

    UFUNCTION(BlueprintCallable, Category = "HUD|Update")
    void SetContextInteractVisible(bool bVisible, const FText& PromptText);

    UFUNCTION(BlueprintCallable, Category = "HUD|Update")
    void RefreshLocalizedLabels();

    UPROPERTY(BlueprintAssignable, Category = "HUD|Events")
    FOnHUDButtonEvent OnSkipCinematicRequested;

    UPROPERTY(BlueprintAssignable, Category = "HUD|Events")
    FOnHUDButtonEvent OnPauseRequested;

    UPROPERTY(BlueprintAssignable, Category = "HUD|Events")
    FOnHUDGraphicsTierSelected OnGraphicsTierSelected;

protected:
    virtual void NativeConstruct() override;
    virtual void NativeDestruct() override;

    // Optional widget bindings authored in WBP_RamayanaTouchHUD
    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Widgets")
    TObjectPtr<USafeZone> SafeAreaContainer;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Widgets")
    TObjectPtr<UCanvasPanel> TouchRootCanvas;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Top")
    TObjectPtr<UProgressBar> HealthBar;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Top")
    TObjectPtr<UProgressBar> StaminaBar;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Top")
    TObjectPtr<UTextBlock> QuestTitleText;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Top")
    TObjectPtr<UTextBlock> QuestObjectiveText;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Top")
    TObjectPtr<UImage> MinimapImage;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Left")
    TObjectPtr<UCanvasPanel> LeftJoystickContainer;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> AttackButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> HeavyAttackButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> AimButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> DodgeButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> JumpButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> GuardParryButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UButton> InteractButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Right")
    TObjectPtr<UTextBlock> InteractLabelText;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Top")
    TObjectPtr<UButton> PauseButton;

    UPROPERTY(BlueprintReadOnly, meta = (BindWidgetOptional), Category = "HUD|Cinematic")
    TObjectPtr<UButton> SkipCinematicButton;

    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "HUD|State")
    TWeakObjectPtr<ARamaPlayerCharacter> BoundPlayer;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "HUD|Layout")
    float CurrentButtonScale = 1.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "HUD|Settings")
    float CurrentTextScale = 1.0f;

    UFUNCTION()
    void HandleHealthChanged(float CurrentHealth, float MaxHealth);

    UFUNCTION()
    void HandleStaminaChanged(float CurrentStamina, float MaxStamina);

    UFUNCTION()
    void HandleInteractionAvailable(AActor* Interactable);

    UFUNCTION()
    void HandleAttackClicked();

    UFUNCTION()
    void HandleHeavyAttackClicked();

    UFUNCTION()
    void HandleAimPressed();

    UFUNCTION()
    void HandleAimReleased();

    UFUNCTION()
    void HandleDodgeClicked();

    UFUNCTION()
    void HandleJumpPressed();

    UFUNCTION()
    void HandleGuardPressed();

    UFUNCTION()
    void HandleGuardReleased();

    UFUNCTION()
    void HandleInteractClicked();

    UFUNCTION()
    void HandlePauseClicked();

    UFUNCTION(BlueprintImplementableEvent, Category = "HUD|Layout")
    void BP_OnApplyButtonOffset(FName ButtonId, const FVector2D& Offset);

    UFUNCTION(BlueprintImplementableEvent, Category = "HUD|Settings")
    void BP_OnSettingsVisualRefresh(float TextScale, bool bReducedMotion);
};
