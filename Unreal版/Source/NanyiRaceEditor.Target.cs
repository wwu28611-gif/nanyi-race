using UnrealBuildTool;

public class NanyiRaceEditorTarget : TargetRules
{
	public NanyiRaceEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("NanyiRace");
	}
}
