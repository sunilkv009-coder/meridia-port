"""Low sun after rain, and a filmic finish."""
import unreal
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); LES.load_level("/Game/Port/Maps/L_Port"); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); have = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}; miss = []
def put(o, **kw):
    for k, v in kw.items():
        try: o.set_editor_property(k, v)
        except Exception as e: miss.append((k, str(e)[:70]))
sun = have["Sun"]; sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-23, yaw=24), False); put(sun.get_component_by_class(unreal.DirectionalLightComponent), intensity=10.5, light_source_angle=.55, use_temperature=True, temperature=5000.0, cloud_shadow_strength=.35, cast_cloud_shadows=False)
put(have["HeightFog"].get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=.0048, start_distance=150000.0, directional_inscattering_exponent=10.0, fog_inscattering_luminance=unreal.LinearColor(.58, .70, .84, 1), directional_inscattering_luminance=unreal.LinearColor(.75, .52, .30, 1))
put(have["SkyLight"].get_component_by_class(unreal.SkyLightComponent), intensity=1.15)
pp = have["PostProcess"]; s = pp.get_editor_property("settings")
for k, v in dict(auto_exposure_bias=.12, bloom_intensity=.45, vignette_intensity=.38, film_grain_intensity=.12, sharpen=.55, scene_fringe_intensity=.12, white_temp=5950.0, color_saturation=unreal.Vector4(.94, .94, .94, 1), color_contrast=unreal.Vector4(1.1, 1.1, 1.1, 1), film_toe=.5, ambient_occlusion_intensity=.7, lumen_scene_detail=2.0, lumen_final_gather_quality=1.5, lumen_reflection_quality=1.5, lumen_max_roughness_to_trace_reflections=.5).items():
    try: s.set_editor_property(k, v); s.set_editor_property("override_" + k, True)
    except Exception as e: miss.append((k, str(e)[:70]))
pp.set_editor_property("settings", s); LES.save_current_level(); str(("missing", miss))
