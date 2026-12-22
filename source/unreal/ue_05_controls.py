"""Camera rig, phase/area UI, game mode."""
import unreal, json
LAY = json.load(open(r"E:\port_demo\art\layout.json"))
EAL, BEL, AT = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary, unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/Port/Blueprints"; RIG, UI, GM = D + "/BP_PortRig", D + "/WBP_PortUI", D + "/BP_PortGameMode"
WS = unreal.get_editor_subsystem(unreal.WidgetBlueprintEditorSubsystem)
LC = unreal.LinearColor
def new_bp(path, parent):
    if EAL.does_asset_exist(path): return EAL.load_asset(path), False
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", parent)
    return AT.create_asset(path.split("/")[-1], D, unreal.Blueprint, f), True
# ---------------- widget tree
areas = list(LAY["areas"].items())
if not EAL.does_asset_exist(UI):
    w = WS.create_widget_blueprint(D, "WBP_PortUI", unreal.UserWidget)
    add = lambda c, n, p=None: WS.create_and_add_widget(w, c, n, p)
    root = add(unreal.CanvasPanel, "Root").widget
    def place(info, anchor, align, pos, auto=True):
        s = info.slot; s.set_anchors(unreal.Anchors(unreal.Vector2D(*anchor), unreal.Vector2D(*anchor))); s.set_alignment(unreal.Vector2D(*align)); s.set_position(unreal.Vector2D(*pos)); s.set_auto_size(auto)
    def text(n, p, t, size, col=LC(1, 1, 1, 1)):
        i = add(unreal.TextBlock, n, p); x = i.widget; x.set_text(t); f = x.get_editor_property("font"); f.set_editor_property("size", size); x.set_font(f); x.set_color_and_opacity(unreal.SlateColor(col)); return i
    def bar(n, cls):
        b = add(unreal.Border, n, root); b.widget.set_brush_color(LC(.012, .022, .032, .82)); b.widget.set_padding(unreal.Margin(12, 10, 12, 10)); return b, add(cls, n + "Box", b.widget).widget
    def button(n, box, label, pad):
        i = add(unreal.Button, n, box); i.slot.set_padding(pad); i.widget.set_editor_property("is_focusable", False)
        t = text(n + "_Text", i.widget, label, 13); t.slot.set_padding(unreal.Margin(12, 8, 12, 8))
    b, box = bar("PhaseBar", unreal.HorizontalBox); place(b, (.5, 1), (.5, 1), (0, -28))
    for i, n in enumerate(LAY["phases"]): button("PhaseBtn_%d" % i, box, "%d  %s" % (i + 1, n), unreal.Margin(4, 0, 4, 0))
    b, box = bar("AreaBar", unreal.VerticalBox); place(b, (0, .5), (0, .5), (28, 0))
    for i, (k, a) in enumerate(areas): button("AreaBtn_%d" % i, box, a["label"], unreal.Margin(0, 3, 0, 3))
    b, box = bar("TitleBar", unreal.VerticalBox); place(b, (0, 0), (0, 0), (28, 28))
    text("PhaseTitle", box, "Survey and dredging", 26); text("AreaTitle", box, "Full port", 15, LC(1, .62, .16, 1))
    h = text("Help", root, "Right-drag to orbit   Wheel to zoom   1-6 for phases   Left / Right to step", 11, LC(1, 1, 1, .75)); place(h, (1, 0), (1, 0), (-28, 28))
    WS.compile_widget_blueprint(w); EAL.save_loaded_asset(w)
w = EAL.load_asset(UI)
for i in WS.get_widgets(w).get_editor_property("widgets") if hasattr(WS.get_widgets(w), "get_editor_property") else []:
    if i.widget_name in ("PhaseTitle", "AreaTitle") and not i.is_variable: WS.toggle_widget_as_variable(w, i.widget, True)
WS.compile_widget_blueprint(w)
# ---------------- rig
rig, fresh = new_bp(RIG, unreal.Pawn)
T = BEL.get_basic_type_by_name; vec = BEL.get_struct_type(unreal.Vector.static_struct()); rot = BEL.get_struct_type(unreal.Rotator.static_struct())
if fresh:
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); hs = sub.k2_gather_subobject_data_for_blueprint(rig)
    p = unreal.AddNewSubobjectParams(); p.set_editor_property("parent_handle", hs[0]); p.set_editor_property("new_class", unreal.CameraComponent); p.set_editor_property("blueprint_context", rig)
    h, why = sub.add_new_subobject(p); sub.rename_subobject(h, "Camera")
    arr = BEL.get_array_type; F, I, S = T("real"), T("int"), T("string")
    for n, t in dict(Phase=I, Area=I, TLoc=vec, CLoc=vec, TRot=rot, CRot=rot, TDist=F, CDist=F, AreaLoc=arr(vec), AreaRot=arr(rot), AreaDist=arr(F), AreaNames=arr(S), PhaseNames=arr(S), UI=BEL.get_object_reference_type(EAL.load_blueprint_class(UI))).items(): BEL.add_member_variable(rig, n, t)
    BEL.compile_blueprint(rig)
W = "BlueprintToolsets.BlueprintDslToolset.Write"
c = lambda r, g, b, a=1: "(struct :`R` %g :`G` %g :`B` %g :`A` %g)" % (r, g, b, a)
ui1 = "(event `Refresh` (params (NewPhase :type Integer) (NewArea :type Integer) (PhaseName :type String) (AreaName :type String))\n  (`TextBlock.SetText` (`self.PhaseTitle`) (`KismetTextLibrary.Conv_StringToText` PhaseName))\n  (`TextBlock.SetText` (`self.AreaTitle`) (`KismetTextLibrary.Conv_StringToText` AreaName))\n"
for k, v in (("Phase", "NewPhase"), ("Area", "NewArea")):
    for i in range(6): ui1 += "  (`Button.SetBackgroundColor` (`self.%sBtn_%d`) (`KismetMathLibrary.SelectColor` %s %s (== %s %d)))\n" % (k, i, c(.95, .42, .04), c(.16, .22, .28, .95), v, i)
r1 = await call_tool(W, assetPath=UI + ".WBP_PortUI", dsl=ui1 + ")", scope="EventGraph"); BEL.compile_blueprint(w)
RD = '''
(event `ApplyUI`
  (if (`KismetSystemLibrary.IsValid` (`self.UI`))
    (`%(UI)s.Refresh` (`self.UI`) (`self.Phase`) (`self.Area`) (`|GetArrayItem` (`self.PhaseNames`) (`self.Phase`)) (`|GetArrayItem` (`self.AreaNames`) (`self.Area`)))))
(event `SetPhase` (params (Index :type Integer))
  ; Switch the level to one of the six phase variants
  (set `self.Phase` (`KismetMathLibrary.Clamp` Index 0 5))
  (bind _lvs (cast `LevelVariantSetsActor` (`GameplayStatics.GetActorOfClass` :`ActorClass` "/Script/VariantManagerContent.LevelVariantSetsActor") :!pure true))
  (`LevelVariantSetsActor.SwitchOnVariantByIndex` _lvs 0 (`self.Phase`))
  (`self.SetArea` (`self.Area`)))
(event `SetArea` (params (Index :type Integer))
  ; Fly the camera to an area
  (set `self.Area` (`KismetMathLibrary.Clamp` Index 0 5))
  (set `self.TLoc` (`|GetArrayItem` (`self.AreaLoc`) (+ (* (`self.Phase`) 6) (`self.Area`))))
  (set `self.TRot` (`|GetArrayItem` (`self.AreaRot`) (+ (* (`self.Phase`) 6) (`self.Area`))))
  (set `self.TDist` (`|GetArrayItem` (`self.AreaDist`) (+ (* (`self.Phase`) 6) (`self.Area`))))
  (`self.ApplyUI`))
(event `Zoom` (params (Factor :type Float))
  (set `self.TDist` (`KismetMathLibrary.FClamp` (* (`self.TDist`) Factor) 4000.0 260000.0)))
(event `self.ReceiveBeginPlay`
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (set `PlayerController.bShowMouseCursor` _pc true)
  (bind _ui (`|CreateWidget` :`Class` "%(UI)s.WBP_PortUI_C" :`OwningPlayer` _pc))
  (set `self.UI` _ui)
  (`UserWidget.AddToViewport` :`self` _ui)
  (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` :`PlayerController` _pc :`bHideCursorDuringCapture` false)
  (`self.SetArea` 0)
  (set `self.CLoc` (`self.TLoc`))
  (set `self.CRot` (`self.TRot`))
  (set `self.CDist` (* (`self.TDist`) 1.25))
  (`self.SetPhase` 0))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (bind _tpc (`GameplayStatics.GetPlayerController` 0))
  (if (`PlayerController.IsInputKeyDown` _tpc (struct :`KeyName` "RightMouseButton"))
    (bind (_dx _dy) (`PlayerController.GetInputMouseDelta` _tpc))
    (set `self.TRot` (`KismetMathLibrary.MakeRotator` :`Roll` 0.0 :`Pitch` (`KismetMathLibrary.FClamp` (+ (.pitch (`self.TRot`)) (* _dy 2.5)) -85.0 -6.0) :`Yaw` (+ (.yaw (`self.TRot`)) (* _dx 2.5)))))
  ; Ease towards the target view
  (set `self.CLoc` (`KismetMathLibrary.VInterpTo` (`self.CLoc`) (`self.TLoc`) DeltaSeconds 2.6))
  (set `self.CRot` (`KismetMathLibrary.RInterpTo` (`self.CRot`) (`self.TRot`) DeltaSeconds 3.2))
  (set `self.CDist` (`KismetMathLibrary.FInterpTo` (`self.CDist`) (`self.TDist`) DeltaSeconds 2.6))
  (`self.K2_SetActorLocationAndRotation` :`NewLocation` (- (`self.CLoc`) (* (`KismetMathLibrary.GetForwardVector` (`self.CRot`)) (`self.CDist`))) :`NewRotation` (`self.CRot`)))
''' % dict(UI=UI)
for i, k in enumerate("One Two Three Four Five Six".split()): RD += "(event `Key|%s` (:`Pressed` (`self.SetPhase` %d)))\n" % (k, i)
RD += "(event `Key|Right` (:`Pressed` (`self.SetPhase` (+ (`self.Phase`) 1))))\n(event `Key|Left` (:`Pressed` (`self.SetPhase` (- (`self.Phase`) 1))))\n(event `Key|MouseScrollUp` (:`Pressed` (`self.Zoom` 0.85)))\n(event `Key|MouseScrollDown` (:`Pressed` (`self.Zoom` 1.18)))\n"
r2 = await call_tool(W, assetPath=RIG + ".BP_PortRig", dsl=RD, scope="EventGraph"); BEL.compile_blueprint(rig)
ui2 = "".join("(event `self.%sBtn_%d.OnClicked`\n  (bind _%s%d (cast `%s` (`self.GetOwningPlayerPawn`)))\n  (`%s.Set%s` _%s%d %d))\n" % (k, i, k, i, RIG, RIG, k, k, i, i) for k in ("Phase", "Area") for i in range(6))
r3 = await call_tool(W, assetPath=UI + ".WBP_PortUI", dsl=ui2, scope="EventGraph"); ok = WS.compile_widget_blueprint(w)
cdo = unreal.get_default_object(EAL.load_blueprint_class(RIG)); V = unreal.Vector
VW = LAY["views"]
cdo.set_editor_property("AreaLoc", [V(t[0] * 100, -t[1] * 100, t[2] * 100) for t, d, y, p in VW])
cdo.set_editor_property("AreaRot", [unreal.Rotator(roll=0, pitch=p, yaw=-y) for t, d, y, p in VW])
cdo.set_editor_property("AreaDist", [d * 100.0 for t, d, y, p in VW]); cdo.set_editor_property("AreaNames", [a["label"] for _, a in areas]); cdo.set_editor_property("PhaseNames", LAY["phases"])
gm, _ = new_bp(GM, unreal.GameModeBase); BEL.compile_blueprint(gm); g = unreal.get_default_object(EAL.load_blueprint_class(GM)); g.set_editor_property("default_pawn_class", EAL.load_blueprint_class(RIG))
for b in (w, rig, gm): EAL.save_loaded_asset(b)
str((ok, [str(r)[:500] for r in (r1, r2, r3)], "arrays", len(cdo.get_editor_property("AreaLoc"))))
