// Ramayana — The Divine Journey
// UE 5.4+/5.5-5.8 Game Target Rules (uncompiled on headless Linux devbox)

using UnrealBuildTool;
using System.Collections.Generic;

public class RamayanaTarget : TargetRules
{
    public RamayanaTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.AddRange(new string[] { "Ramayana" });
    }
}
