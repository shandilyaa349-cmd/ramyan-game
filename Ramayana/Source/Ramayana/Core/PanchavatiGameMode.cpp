// Ramayana — The Divine Journey
// PanchavatiGameMode.cpp — Vertical slice flow & checkpoint persistence.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Core/PanchavatiGameMode.h"
#include "Characters/RamaPlayerCharacter.h"
#include "UI/RamayanaTouchHUDWidget.h"
#include "Quests/QuestSubsystem.h"
#include "Save/SaveSubsystem.h"
#include "Localization/LocalizationSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Blueprint/UserWidget.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "Ramayana.h"

APanchavatiGameMode::APanchavatiGameMode()
{
    DefaultPawnClass = ARamaPlayerCharacter::StaticClass();
}

void APanchavatiGameMode::BeginPlay()
{
    Super::BeginPlay();

    if (APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0))
    {
        ActiveCheckpointTransform = PlayerPawn->GetActorTransform();
    }

    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            bool bRecovered = false;
            SaveSys->LoadWithRecovery(bRecovered);
            if (ULocalizationSubsystem* LocSys = GI->GetSubsystem<ULocalizationSubsystem>())
            {
                LocSys->SetLanguage(SaveSys->GetUserSettings().LanguageCode);
            }
        }
    }

    if (TouchHUDClass)
    {
        if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
        {
            ActiveHUDWidget = CreateWidget<URamayanaTouchHUDWidget>(PC, TouchHUDClass);
            if (ActiveHUDWidget)
            {
                ActiveHUDWidget->AddToViewport();
                ActiveHUDWidget->OnSkipCinematicRequested.AddDynamic(this, &APanchavatiGameMode::SkipIntroCinematic);
            }
        }
    }

    StartIntroCinematic();
}

void APanchavatiGameMode::StartIntroCinematic()
{
    TransitionToPhase(EPanchavatiSlicePhase::IntroCinematic);
    if (ActiveHUDWidget)
    {
        ActiveHUDWidget->SetSkipCinematicVisible(true);
    }
    BP_PlayIntroCinematic();
}

void APanchavatiGameMode::SkipIntroCinematic()
{
    BP_StopIntroCinematic();
    if (ActiveHUDWidget)
    {
        ActiveHUDWidget->SetSkipCinematicVisible(false);
    }

    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->RegisterDefaultPanchavatiQuests();
            QuestSys->StartQuest(TEXT("Q_PANCHAVATI_MAIN"));
            QuestSys->StartQuest(TEXT("Q_PANCHAVATI_SHRINE"));
        }
    }

    NotifyCheckpointReached(TEXT("CP_PANCHAVATI_START"), ActiveCheckpointTransform);
    TransitionToPhase(EPanchavatiSlicePhase::Exploration);
}

void APanchavatiGameMode::NotifyCheckpointReached(FName CheckpointTag, const FTransform& RespawnTransform)
{
    ActiveCheckpointTag = CheckpointTag;
    ActiveCheckpointTransform = RespawnTransform;

    if (UGameInstance* GI = GetGameInstance())
    {
        if (USaveSubsystem* SaveSys = GI->GetSubsystem<USaveSubsystem>())
        {
            float Health = 120.0f;
            float Stamina = 100.0f;
            if (const ARamaPlayerCharacter* Rama = Cast<ARamaPlayerCharacter>(UGameplayStatics::GetPlayerPawn(GI, 0)))
            {
                Health = Rama->GetCurrentHealth();
                Stamina = Rama->GetCurrentStamina();
            }
            SaveSys->SaveCurrentState(ActiveCheckpointTransform, ActiveCheckpointTag, Health, Stamina);
        }
    }
}

void APanchavatiGameMode::NotifyHermitageReached()
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->AdvanceObjective(TEXT("Q_PANCHAVATI_MAIN"), TEXT("OBJ_REACH_HERMITAGE"), 1);
        }
    }
}

void APanchavatiGameMode::NotifyLakshmanaSpoken()
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->AdvanceObjective(TEXT("Q_PANCHAVATI_MAIN"), TEXT("OBJ_SPEAK_LAKSHMANA"), 1);
        }
    }
}

void APanchavatiGameMode::NotifyBoundaryMarkerInspected()
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->AdvanceObjective(TEXT("Q_PANCHAVATI_MAIN"), TEXT("OBJ_INSPECT_MARKER"), 1);
        }
    }
    TransitionToPhase(EPanchavatiSlicePhase::Encounter);
}

void APanchavatiGameMode::NotifyEnemyDefeated(AActor* DefeatedEnemy)
{
    if (!DefeatedEnemy)
    {
        return;
    }
    ++DefeatedScoutCount;
    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->AdvanceObjective(TEXT("Q_PANCHAVATI_MAIN"), TEXT("OBJ_CLEAR_SCOUTS"), 1);
        }
    }

    if (DefeatedScoutCount >= RequiredScoutsToDefeat)
    {
        TransitionToPhase(EPanchavatiSlicePhase::AltarFinale);
    }
}

void APanchavatiGameMode::NotifyAltarActivated()
{
    if (UGameInstance* GI = GetGameInstance())
    {
        if (UQuestSubsystem* QuestSys = GI->GetSubsystem<UQuestSubsystem>())
        {
            QuestSys->AdvanceObjective(TEXT("Q_PANCHAVATI_MAIN"), TEXT("OBJ_ACTIVATE_ALTAR"), 1);
            QuestSys->CompleteQuest(TEXT("Q_PANCHAVATI_MAIN"));
        }
    }
    NotifyCheckpointReached(TEXT("CP_PANCHAVATI_COMPLETE"), ActiveCheckpointTransform);
    TransitionToPhase(EPanchavatiSlicePhase::Completed);
    BP_OnSliceCompleted();
}

void APanchavatiGameMode::RespawnAtActiveCheckpoint()
{
    if (ARamaPlayerCharacter* Rama = Cast<ARamaPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
    {
        Rama->ResetToTransform(ActiveCheckpointTransform);
    }
}

void APanchavatiGameMode::TransitionToPhase(EPanchavatiSlicePhase NewPhase)
{
    if (CurrentPhase == NewPhase)
    {
        return;
    }
    CurrentPhase = NewPhase;
    UE_LOG(LogRamayana, Log, TEXT("Panchavati slice phase -> %d"), static_cast<int32>(NewPhase));
    OnPhaseChanged.Broadcast(NewPhase);
}
