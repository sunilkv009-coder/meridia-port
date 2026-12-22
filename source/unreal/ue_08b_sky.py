import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
# sky
have = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
sc = have["Sun"].get_component_by_class(unreal.DirectionalLightComponent); sc.set_intensity(9.0); sc.set_editor_property("light_source_angle", .7)
have["Sun"].set_actor_rotation(unreal.Rotator(roll=0, pitch=-34, yaw=-52), False)
if "Clouds" not in have: k = EAS.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)); k.set_actor_label("Clouds"); k.set_folder_path("Lighting")
fg = have["HeightFog"].get_component_by_class(unreal.ExponentialHeightFogComponent); fg.set_editor_property("fog_density", .0035); fg.set_editor_property("fog_height_falloff", .06); fg.set_editor_property("start_distance", 60000.0); fg.set_editor_property("sky_atmosphere_ambient_contribution_color_scale", unreal.LinearColor(1, 1, 1, 1))
pp = have["PostProcess"]; s = pp.get_editor_property("settings")
for k in ('auto_exposure_min_brightness', 'auto_exposure_max_brightness'): s.set_editor_property('override_' + k, False)
for k, v in dict(auto_exposure_bias=0.0, white_temp=6400.0, color_contrast=unreal.Vector4(1.06, 1.06, 1.06, 1), color_saturation=unreal.Vector4(1.04, 1.04, 1.04, 1), ambient_occlusion_intensity=.6).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
"sky ok"
