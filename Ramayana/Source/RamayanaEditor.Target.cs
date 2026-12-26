// Ramayana — The Divine Journey
// UE 5.4+/5.5-5.8 Editor Target Rules (uncompiled on headless Linux devbox)

using UnrealBuildTool;
using System.Collections.Generic;

public class RamayanaEditorTarget : TargetRules
{
    public RamayanaEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.AddRange(new string[] { "Ramayana" });
    }
}
