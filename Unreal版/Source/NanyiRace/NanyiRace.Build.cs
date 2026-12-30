using UnrealBuildTool;

public class NanyiRace : ModuleRules
{
	public NanyiRace(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "ApplicationCore", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore", "AudioMixer"
		});
	}
}
