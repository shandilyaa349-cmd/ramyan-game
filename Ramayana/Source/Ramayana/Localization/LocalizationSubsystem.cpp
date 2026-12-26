// Ramayana — The Divine Journey
// LocalizationSubsystem.cpp — Offline JSON loader for en, hi_roman, and hi_devanagari.
// NOTE: Uncompiled on headless Linux devbox (UE 5.4+/5.5-5.8 compatible).

#include "Localization/LocalizationSubsystem.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Font.h"
#include "Ramayana.h"

void ULocalizationSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    SetLanguage(TEXT("en"));
}

FString ULocalizationSubsystem::ResolveLocalizationFilePath(const FString& LocaleCode)
{
    const FString FileName = FString::Printf(TEXT("%s.json"), *LocaleCode);
    return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Localization"), FileName);
}

bool ULocalizationSubsystem::SetLanguage(const FString& LocaleCode)
{
    static const TArray<FString> AllowedLocales = { TEXT("en"), TEXT("hi_roman"), TEXT("hi_devanagari") };
    if (!AllowedLocales.Contains(LocaleCode))
    {
        UE_LOG(LogRamayanaLoc, Warning, TEXT("Unsupported locale '%s'; falling back to 'en'."), *LocaleCode);
        return LoadLocaleFile(TEXT("en"));
    }

    if (LoadLocaleFile(LocaleCode))
    {
        OnLanguageChanged.Broadcast(CurrentLocale, CurrentFontHint);
        return true;
    }

    if (LocaleCode != TEXT("en"))
    {
        UE_LOG(LogRamayanaLoc, Warning, TEXT("Failed loading '%s'; attempting fallback to 'en'."), *LocaleCode);
        if (LoadLocaleFile(TEXT("en")))
        {
            OnLanguageChanged.Broadcast(CurrentLocale, CurrentFontHint);
            return false;
        }
    }
    return false;
}

bool ULocalizationSubsystem::LoadLocaleFile(const FString& LocaleCode)
{
    const FString FullPath = ResolveLocalizationFilePath(LocaleCode);
    FString JsonText;
    if (!FFileHelper::LoadFileToString(JsonText, *FullPath))
    {
        UE_LOG(LogRamayanaLoc, Warning, TEXT("Could not read localization file: %s"), *FullPath);
        return false;
    }

    TSharedPtr<FJsonObject> RootObj;
    const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
    if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
    {
        UE_LOG(LogRamayanaLoc, Error, TEXT("Invalid JSON in localization file: %s"), *FullPath);
        return false;
    }

    const TSharedPtr<FJsonObject>* StringsObj = nullptr;
    if (!RootObj->TryGetObjectField(TEXT("strings"), StringsObj) || !StringsObj || !StringsObj->IsValid())
    {
        UE_LOG(LogRamayanaLoc, Error, TEXT("Missing top-level 'strings' map in %s"), *FullPath);
        return false;
    }

    LocalizedStrings.Empty();
    for (const TPair<FString, TSharedPtr<FJsonValue>>& Entry : (*StringsObj)->Values)
    {
        if (Entry.Value.IsValid())
        {
            FString ValueStr;
            if (Entry.Value->TryGetString(ValueStr))
            {
                LocalizedStrings.Add(Entry.Key, ValueStr);
            }
        }
    }

    RootObj->TryGetStringField(TEXT("locale"), CurrentLocale);
    RootObj->TryGetStringField(TEXT("display_name"), CurrentDisplayName);
    RootObj->TryGetStringField(TEXT("direction"), CurrentDirection);
    RootObj->TryGetStringField(TEXT("font_hint"), CurrentFontHint);

    if (CurrentLocale.IsEmpty())
    {
        CurrentLocale = LocaleCode;
    }

    UE_LOG(LogRamayanaLoc, Log, TEXT("Loaded locale '%s' (%d strings, font_hint='%s')"),
        *CurrentLocale, LocalizedStrings.Num(), *CurrentFontHint);
    return true;
}

FText ULocalizationSubsystem::GetLocalizedText(FName Key, const FString& Fallback) const
{
    return FText::FromString(GetLocalizedString(Key.ToString(), Fallback));
}

FString ULocalizationSubsystem::GetLocalizedString(const FString& Key, const FString& Fallback) const
{
    if (const FString* Found = LocalizedStrings.Find(Key))
    {
        return *Found;
    }
    return Fallback.IsEmpty() ? Key : Fallback;
}

void ULocalizationSubsystem::RegisterDevanagariFont(UFont* InDevanagariFont)
{
    DevanagariFont = InDevanagariFont;
}

void ULocalizationSubsystem::RegisterLatinFont(UFont* InLatinFont)
{
    LatinFont = InLatinFont;
}

UFont* ULocalizationSubsystem::GetActiveFont() const
{
    if (CurrentFontHint == TEXT("noto_sans_devanagari") && DevanagariFont)
    {
        return DevanagariFont;
    }
    return LatinFont;
}
