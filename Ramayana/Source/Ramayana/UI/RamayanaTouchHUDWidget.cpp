// Ramayana — The Divine Journey
// RamayanaTouchHUDWidget.cpp — Touch HUD bindings, safe-area/scale control, and settings routing.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "UI/RamayanaTouchHUDWidget.h"
#include "Characters/RamaPlayerCharacter.h"
#include "Save/SaveSubsystem.h"
#include "Localization/LocalizationSubsystem.h"
#include "Components/Widget.h"
#include "Components/ProgressBar.h"
#include "Components/TextBlock.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/SafeZone.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/GameInstance.h"
#include "Ramayana.h"

void URamayanaTouchHUDWidget::NativeConstruct()
{
    Super::NativeConstruct();

    if (AttackButton)        AttackButton->OnClicked.AddDynamic(this, &URamayanaTouchHUDWidget::HandleAttackClicked);
    if (HeavyAttackButton)   HeavyAttackButton->OnClicked.AddDynamic(this, &URamayanaTouchHUDWidget::HandleHeavyAttackClicked);
    if (AimButton)
    {
        AimButton->OnPressed.AddDynamic(this, &URamayanaTouchHUDWidget::HandleAimPressed);
        AimButton->OnReleased.AddDynamic(this, &URamayanaTouchHUDWidget::HandleAimReleased);
    }
    if (DodgeButton)         DodgeButton->OnClicked.AddDynamic(this, &URamayanaTouchHUDWidget::HandleDodgeClicked);
    if (JumpButton)          JumpButton->OnPressed.AddDynamic(this, &URamayanaTouchHUDWidget::HandleJumpPressed);
    if (GuardParryButton)
    {
        GuardParryButton->OnPressed.AddDynamic(this, &URamayanaTouchHUDWidget::HandleGuardPressed);
        GuardParryButton->OnReleased.AddDynamic(this, &URamayanaTouchHUDWidget::HandleGuardReleased);
    }
    if (InteractButton)      InteractButton->OnClicked.AddDynamic(this, &URamayanaTouchHUDWidget::HandleInteractClicked);
    if (PauseButton)         PauseButton->OnClicked.AddDynamic(this, &URamayanaTouchHUDWidget::HandlePauseClicked);
    if (SkipCinematicButton) SkipCinematicButton->OnClicked.AddDynamic(this, &URamayanaTouchHUDWidget::OnSkipCinematicPressed);

    SetSkipCinematicVisible(false);
    SetContextInteractVisible(false, FText::GetEmpty());

    if (ARamaPlayerCharacter* Rama = Cast<ARamaPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
    {
        BindToPlayerCharacter(Rama);
    }

    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            const FRamayanaUserSettings& Settings = SaveSys->GetUserSettings();
            ApplyTouchLayout(Settings.TouchLayout);
            CurrentTextScale = Settings.TextSizeScale;
            BP_OnSettingsVisualRefresh(CurrentTextScale, Settings.bReducedMotion);
        }
    }

    RefreshLocalizedLabels();
}

void URamayanaTouchHUDWidget::NativeDestruct()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get())
    {
        Rama->OnHealthChanged.RemoveDynamic(this, &URamayanaTouchHUDWidget::HandleHealthChanged);
        Rama->OnStaminaChanged.RemoveDynamic(this, &URamayanaTouchHUDWidget::HandleStaminaChanged);
        Rama->OnInteractionAvailable.RemoveDynamic(this, &URamayanaTouchHUDWidget::HandleInteractionAvailable);
    }
    Super::NativeDestruct();
}

void URamayanaTouchHUDWidget::BindToPlayerCharacter(ARamaPlayerCharacter* PlayerChar)
{
    if (!PlayerChar)
    {
        return;
    }
    BoundPlayer = PlayerChar;
    PlayerChar->OnHealthChanged.AddUniqueDynamic(this, &URamayanaTouchHUDWidget::HandleHealthChanged);
    PlayerChar->OnStaminaChanged.AddUniqueDynamic(this, &URamayanaTouchHUDWidget::HandleStaminaChanged);
    PlayerChar->OnInteractionAvailable.AddUniqueDynamic(this, &URamayanaTouchHUDWidget::HandleInteractionAvailable);

    HandleHealthChanged(PlayerChar->GetCurrentHealth(), PlayerChar->GetMaxHealth());
    HandleStaminaChanged(PlayerChar->GetCurrentStamina(), PlayerChar->GetMaxStamina());
}

void URamayanaTouchHUDWidget::SendVirtualJoystickInput(const FVector2D& NormalizedAxis)
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get())
    {
        Rama->TouchMove(NormalizedAxis);
    }
}

void URamayanaTouchHUDWidget::SendTouchLookDelta(const FVector2D& Delta)
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get())
    {
        Rama->TouchLook(Delta);
    }
}

void URamayanaTouchHUDWidget::SetGlobalButtonScale(float NewScale)
{
    CurrentButtonScale = FMath::Clamp(NewScale, 0.7f, 1.45f);
    const FVector2D ScaleVec(CurrentButtonScale, CurrentButtonScale);

    auto ScaleWidget = [&ScaleVec](UWidget* W)
    {
        if (W)
        {
            W->SetRenderScale(ScaleVec);
        }
    };

    ScaleWidget(LeftJoystickContainer);
    ScaleWidget(AttackButton);
    ScaleWidget(HeavyAttackButton);
    ScaleWidget(AimButton);
    ScaleWidget(DodgeButton);
    ScaleWidget(JumpButton);
    ScaleWidget(GuardParryButton);
    ScaleWidget(InteractButton);
}

void URamayanaTouchHUDWidget::SetButtonOffset(FName ButtonId, const FVector2D& Offset)
{
    BP_OnApplyButtonOffset(ButtonId, Offset);
}

void URamayanaTouchHUDWidget::ApplyTouchLayout(const FRamayanaTouchControlLayout& Layout)
{
    SetGlobalButtonScale(Layout.GlobalButtonScale);
    for (const TPair<FName, FVector2D>& Pair : Layout.ButtonOffsets)
    {
        SetButtonOffset(Pair.Key, Pair.Value);
    }
}

void URamayanaTouchHUDWidget::SetSkipCinematicVisible(bool bVisible)
{
    if (SkipCinematicButton)
    {
        SkipCinematicButton->SetVisibility(bVisible ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
    }
}

void URamayanaTouchHUDWidget::OnSkipCinematicPressed()
{
    SetSkipCinematicVisible(false);
    OnSkipCinematicRequested.Broadcast();
}

void URamayanaTouchHUDWidget::ApplyGraphicsTierSetting(ERamayanaGraphicsTier Tier)
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            FRamayanaUserSettings Settings = SaveSys->GetUserSettings();
            Settings.GraphicsTier = Tier;
            SaveSys->UpdateUserSettings(Settings, true);
        }
    }
    OnGraphicsTierSelected.Broadcast(Tier);
}

void URamayanaTouchHUDWidget::ApplyLookSensitivitySetting(float Sensitivity)
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            FRamayanaUserSettings Settings = SaveSys->GetUserSettings();
            Settings.LookSensitivity = FMath::Clamp(Sensitivity, 0.2f, 3.0f);
            SaveSys->UpdateUserSettings(Settings, true);
        }
    }
}

void URamayanaTouchHUDWidget::ApplyVolumeSettings(float MasterVol, float MusicVol, float SFXVol)
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            FRamayanaUserSettings Settings = SaveSys->GetUserSettings();
            Settings.MasterVolume = FMath::Clamp(MasterVol, 0.0f, 1.0f);
            Settings.MusicVolume = FMath::Clamp(MusicVol, 0.0f, 1.0f);
            Settings.SFXVolume = FMath::Clamp(SFXVol, 0.0f, 1.0f);
            SaveSys->UpdateUserSettings(Settings, true);
        }
    }
}

void URamayanaTouchHUDWidget::ApplyTextSizeSetting(float TextScale)
{
    CurrentTextScale = FMath::Clamp(TextScale, 0.85f, 1.4f);
    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            FRamayanaUserSettings Settings = SaveSys->GetUserSettings();
            Settings.TextSizeScale = CurrentTextScale;
            SaveSys->UpdateUserSettings(Settings, true);
            BP_OnSettingsVisualRefresh(CurrentTextScale, Settings.bReducedMotion);
        }
    }
}

void URamayanaTouchHUDWidget::ApplyReducedMotionSetting(bool bReducedMotion)
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            FRamayanaUserSettings Settings = SaveSys->GetUserSettings();
            Settings.bReducedMotion = bReducedMotion;
            SaveSys->UpdateUserSettings(Settings, true);
            BP_OnSettingsVisualRefresh(CurrentTextScale, bReducedMotion);
        }
    }
}

void URamayanaTouchHUDWidget::ApplyLanguageSetting(const FString& LocaleCode)
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (ULocalizationSubsystem* LocSys = GI->GetSubsystem<ULocalizationSubsystem>())
        {
            LocSys->SetLanguage(LocaleCode);
        }
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            FRamayanaUserSettings Settings = SaveSys->GetUserSettings();
            Settings.LanguageCode = LocaleCode;
            SaveSys->UpdateUserSettings(Settings, true);
        }
    }
    RefreshLocalizedLabels();
}

void URamayanaTouchHUDWidget::RefreshQuestBanner(const FText& QuestTitle, const FText& ObjectiveText)
{
    if (QuestTitleText)     QuestTitleText->SetText(QuestTitle);
    if (QuestObjectiveText) QuestObjectiveText->SetText(ObjectiveText);
}

void URamayanaTouchHUDWidget::SetContextInteractVisible(bool bVisible, const FText& PromptText)
{
    if (InteractButton)
    {
        InteractButton->SetVisibility(bVisible ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
    }
    if (InteractLabelText)
    {
        InteractLabelText->SetText(PromptText);
    }
}

void URamayanaTouchHUDWidget::RefreshLocalizedLabels()
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (ULocalizationSubsystem* LocSys = GI->GetSubsystem<ULocalizationSubsystem>())
        {
            if (InteractLabelText)
            {
                InteractLabelText->SetText(LocSys->GetLocalizedText(TEXT("action.interact"), TEXT("Interact")));
            }
        }
    }
}

void URamayanaTouchHUDWidget::HandleHealthChanged(float CurrentHealth, float MaxHealth)
{
    if (HealthBar && MaxHealth > 0.0f)
    {
        HealthBar->SetPercent(FMath::Clamp(CurrentHealth / MaxHealth, 0.0f, 1.0f));
    }
}

void URamayanaTouchHUDWidget::HandleStaminaChanged(float CurrentStamina, float MaxStamina)
{
    if (StaminaBar && MaxStamina > 0.0f)
    {
        StaminaBar->SetPercent(FMath::Clamp(CurrentStamina / MaxStamina, 0.0f, 1.0f));
    }
}

void URamayanaTouchHUDWidget::HandleInteractionAvailable(AActor* Interactable)
{
    if (Interactable)
    {
        FText Prompt = FText::FromString(TEXT("Interact"));
        if (UGameInstance* GI = GetGameInstance())
        {
            if (ULocalizationSubsystem* LocSys = GI->GetSubsystem<ULocalizationSubsystem>())
            {
                Prompt = LocSys->GetLocalizedText(TEXT("action.interact"), TEXT("Interact"));
            }
        }
        SetContextInteractVisible(true, Prompt);
    }
    else
    {
        SetContextInteractVisible(false, FText::GetEmpty());
    }
}

void URamayanaTouchHUDWidget::HandleAttackClicked()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->TriggerLightMelee();
}

void URamayanaTouchHUDWidget::HandleHeavyAttackClicked()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->TriggerHeavyMelee();
}

void URamayanaTouchHUDWidget::HandleAimPressed()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->StartAim();
}

void URamayanaTouchHUDWidget::HandleAimReleased()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get())
    {
        Rama->TriggerFireArrow();
        Rama->StopAim();
    }
}

void URamayanaTouchHUDWidget::HandleDodgeClicked()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->TriggerDodge();
}

void URamayanaTouchHUDWidget::HandleJumpPressed()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->Jump();
}

void URamayanaTouchHUDWidget::HandleGuardPressed()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->StartGuard();
}

void URamayanaTouchHUDWidget::HandleGuardReleased()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->StopGuard();
}

void URamayanaTouchHUDWidget::HandleInteractClicked()
{
    if (ARamaPlayerCharacter* Rama = BoundPlayer.Get()) Rama->TriggerInteract();
}

void URamayanaTouchHUDWidget::HandlePauseClicked()
{
    OnPauseRequested.Broadcast();
}
