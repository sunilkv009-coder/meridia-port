import unreal
EAL, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
P = "/Game/Port/Blueprints/BP_PortMover"
DSL = '''
(event `self.ReceiveBeginPlay`
  ; Remember where the actor was placed
  (bind _rt (`SceneComponent.GetRelativeTransform` (`self.StaticMeshComponent`)))
  (set `self.BaseLoc` (.location _rt))
  (set `self.BaseRot` (.rotation _rt)))
(event `self.ReceiveTick` (params (DeltaSeconds))
  ; Only move what the current phase shows
  (if (`SceneComponent.IsVisible` (`self.StaticMeshComponent`))
    (set `self.Dist` (`KismetMathLibrary.Fraction` (+ (/ (`KismetSystemLibrary.GetGameTimeInSeconds`) (`self.Period`)) (`self.Offset`))))
    (if (== (`self.Kind`) 1)
      ; Route: walk the points at constant speed
      (set `self.Dist` (* (`self.Dist`) (`|GetArrayItem` (`self.Cum`) (`KismetArrayLibrary.Array_LastIndex` (`self.Cum`)))))
      (for _i (range (`KismetArrayLibrary.Array_LastIndex` (`self.Points`)))
        (if (and (>= (`self.Dist`) (`|GetArrayItem` (`self.Cum`) _i)) (< (`self.Dist`) (`|GetArrayItem` (`self.Cum`) (+ _i 1))))
          (`self.K2_SetActorLocationAndRotation`
            :`NewLocation` (`KismetMathLibrary.VLerp` (`|GetArrayItem` (`self.Points`) _i) (`|GetArrayItem` (`self.Points`) (+ _i 1))
              (/ (- (`self.Dist`) (`|GetArrayItem` (`self.Cum`) _i)) (- (`|GetArrayItem` (`self.Cum`) (+ _i 1)) (`|GetArrayItem` (`self.Cum`) _i))))
            :`NewRotation` (`KismetMathLibrary.RInterpTo` (`self.K2_GetActorRotation`) (`KismetMathLibrary.MakeRotFromX` (- (`|GetArrayItem` (`self.Points`) (+ _i 1)) (`|GetArrayItem` (`self.Points`) _i))) DeltaSeconds 2.5))))
     (else
      (set `self.Wave` (`KismetMathLibrary.DegSin` (* (`self.Dist`) 360.0)))
      (if (== (`self.Kind`) 2)
        ; Slew: swing about the mast
        (`self.K2_SetActorRelativeRotation` :`NewRelativeRotation` (`KismetMathLibrary.MakeRotator` :`Roll` (.roll (`self.BaseRot`)) :`Pitch` (.pitch (`self.BaseRot`)) :`Yaw` (+ (.yaw (`self.BaseRot`)) (* (.z (`self.Amp`)) (`self.Wave`)))))
       (else
        ; Slide: trolleys, gantries, hammers and the train
        (`self.K2_SetActorRelativeLocation` :`NewRelativeLocation` (+ (`self.BaseLoc`) (* (`self.Amp`) (`self.Wave`))))))))))
'''
r = await call_tool("BlueprintToolsets.BlueprintDslToolset.Write", assetPath=P + ".BP_PortMover", dsl=DSL, scope="EventGraph")
bp = EAL.load_asset(P); BEL.compile_blueprint(bp)
cdo = unreal.get_default_object(EAL.load_blueprint_class(P))
t = cdo.get_editor_property("primary_actor_tick"); t.set_editor_property("start_with_tick_enabled", True); cdo.set_editor_property("primary_actor_tick", t)
cdo.set_editor_property("Period", 60.0)
EAL.save_loaded_asset(bp)
str(r)[:3000]
