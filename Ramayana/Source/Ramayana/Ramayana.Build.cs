// Ramayana — The Divine Journey
// UE 5.4+/5.5-5.8 Module Build Rules (uncompiled on headless Linux devbox)
// Offline-first: No online, IAP, analytics, cloud LLM, or paid plugin dependencies.

using UnrealBuildTool;

public class Ramayana : ModuleRules
{
    public Ramayana(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicIncludePaths.AddRange(new string[]
        {
            ModuleDirectory
        });

        PublicDependencyModuleNames.AddRange(new string[]
        {
            "Core",
            "CoreUObject",
            "Engine",
            "InputCore",
            "EnhancedInput",
            "AIModule",
            "GameplayTasks",
            "NavigationSystem",
            "UMG",
            "Slate",
            "SlateCore",
            "Json",
            "JsonUtilities"
        });

        PrivateDependencyModuleNames.AddRange(new string[]
        {
            "ApplicationCore",
            "RenderCore"
        });
    }
}
