// Ramayana — The Divine Journey
// LocalizationSubsystem.h — Offline JSON localization loader matching Content/Localization/{en,hi_roman,hi_devanagari}.json.
// Schema (locked): { locale, display_name, direction, font_hint, strings: { "<section>.<name>": "<text>" } }.
// Supports runtime switching and Devanagari font hook.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "LocalizationSubsystem.generated.h"

class UFont;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnLanguageChanged, const FString&, NewLocale, const FString&, FontHint);

UCLASS()
class RAMAYANA_API ULocalizationSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;

    UFUNCTION(BlueprintCallable, Category = "Localization")
    bool SetLanguage(const FString& LocaleCode);

    UFUNCTION(BlueprintPure, Category = "Localization")
    FText GetLocalizedText(FName Key, const FString& Fallback = TEXT("")) const;

    UFUNCTION(BlueprintPure, Category = "Localization")
    FString GetLocalizedString(const FString& Key, const FString& Fallback = TEXT("")) const;

    UFUNCTION(BlueprintPure, Category = "Localization")
    FString GetCurrentLocale() const { return CurrentLocale; }

    UFUNCTION(BlueprintPure, Category = "Localization")
    FString GetCurrentFontHint() const { return CurrentFontHint; }

    UFUNCTION(BlueprintPure, Category = "Localization")
    FString GetCurrentDisplayName() const { return CurrentDisplayName; }

    UFUNCTION(BlueprintCallable, Category = "Localization|Fonts")
    void RegisterDevanagariFont(UFont* InDevanagariFont);

    UFUNCTION(BlueprintCallable, Category = "Localization|Fonts")
    void RegisterLatinFont(UFont* InLatinFont);

    /** Returns the active UFont matching current locale's font_hint (noto_sans_devanagari vs sans_latin). */
    UFUNCTION(BlueprintPure, Category = "Localization|Fonts")
    UFont* GetActiveFont() const;

    UPROPERTY(BlueprintAssignable, Category = "Localization|Events")
    FOnLanguageChanged OnLanguageChanged;

protected:
    UPROPERTY()
    TMap<FString, FString> LocalizedStrings;

    UPROPERTY()
    FString CurrentLocale = TEXT("en");

    UPROPERTY()
    FString CurrentDisplayName = TEXT("English");

    UPROPERTY()
    FString CurrentDirection = TEXT("ltr");

    UPROPERTY()
    FString CurrentFontHint = TEXT("sans_latin");

    UPROPERTY()
    TObjectPtr<UFont> LatinFont;

    UPROPERTY()
    TObjectPtr<UFont> DevanagariFont;

    bool LoadLocaleFile(const FString& LocaleCode);
    static FString ResolveLocalizationFilePath(const FString& LocaleCode);
};
