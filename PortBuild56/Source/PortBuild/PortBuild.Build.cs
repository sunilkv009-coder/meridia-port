using UnrealBuildTool;
public class PortBuild : ModuleRules
{
	public PortBuild(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "VariantManagerContent" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore", "RHI" });
	}
}
