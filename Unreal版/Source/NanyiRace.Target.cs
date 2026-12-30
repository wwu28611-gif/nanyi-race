using UnrealBuildTool;

public class NanyiRaceTarget : TargetRules
{
	public NanyiRaceTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("NanyiRace");
	}
}
