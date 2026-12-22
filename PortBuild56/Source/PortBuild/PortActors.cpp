#include "PortActors.h"
#include "Algo/BinarySearch.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Camera/CameraComponent.h"
#include "Components/InputComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "LevelVariantSetsActor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
#include "UObject/ConstructorHelpers.h"
#include "PipelineStateCache.h"
#include "UnrealClient.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

DEFINE_LOG_CATEGORY_STATIC(LogPort, Log, All);

APortMover::APortMover()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
}

void APortMover::BeginPlay()
{
	Super::BeginPlay();
	BaseLocation = GetRootComponent()->GetRelativeLocation();
	BaseRotation = GetRootComponent()->GetRelativeRotation();
	if (const UStaticMesh* Mesh = GetStaticMeshComponent()->GetStaticMesh()) { const FBox B = Mesh->GetBoundingBox(); Front = B.Max.X; Rear = B.Min.X; }
	double Sum = 0;
	for (int32 i = 0; i < Points.Num(); ++i)
	{
		if (i > 0) { Sum += FVector::Dist(Points[i - 1], Points[i]); }
		Cumulative.Add(Sum);
	}
	if (Motion != EPortMotion::Route || Points.Num() < 3 || Period <= 0.f) { return; }
	Travelled = Offset * Sum; Cruise = Sum / Period; Speed = Cruise * .5;
	bClosed = FVector::DistSquared2D(Points[0], Points.Last()) < 100;
	// how fast each point can be taken: slower in bends, braking early enough
	Limits.Init(Cruise, Points.Num());
	if (bClosed)
	{
		const int32 N = Points.Num() - 1, K = 4;
		for (int32 i = 0; i < N; ++i)
		{
			const FVector In = Points[i] - Points[(i - K + N) % N], Out = Points[(i + K) % N] - Points[i];
			const double Bend = FMath::Abs(FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(In.Rotation().Yaw, Out.Rotation().Yaw))) / FMath::Max(1.0, (In.Size2D() + Out.Size2D()) * .5);
			Limits[i] = FMath::Min(Cruise, FMath::Sqrt(140.0 / FMath::Max(Bend, 1e-8)));
		}
		for (int32 Pass = 0; Pass < 2; ++Pass) { for (int32 i = N - 1; i >= 0; --i) { Limits[i] = FMath::Min(Limits[i], FMath::Sqrt(FMath::Square(Limits[(i + 1) % N]) + 200.0 * (Cumulative[i + 1] - Cumulative[i]))); } }
		Limits[N] = Limits[0];
	}
	for (const FBox& C : Crossings)
	{
		for (int32 i = 1; i < Points.Num(); ++i) { if (C.IsInsideXY(Points[i]) && !C.IsInsideXY(Points[i - 1])) { Entries.Add(Cumulative[i]); } }
	}
	for (TActorIterator<APortMover> It(GetWorld()); It; ++It)
	{
		if (*It == this) { continue; }
		if (It->bTrain && Crossings.Num()) { Trains.Add(*It); }
		if (It->Motion == EPortMotion::Route && It->Points.Num() == Points.Num() && It->Points[0].Equals(Points[0], 1.0)) { Others.Add(*It); }
	}
}

FVector APortMover::At(double Distance) const
{
	const double Length = Cumulative.Last();
	Distance = bClosed ? FMath::Fmod(FMath::Fmod(Distance, Length) + Length, Length) : FMath::Clamp(Distance, 0.0, Length);
	const int32 i = FMath::Clamp(Algo::UpperBound(Cumulative, Distance) - 1, 0, Points.Num() - 2);
	return FMath::Lerp(Points[i], Points[i + 1], (Distance - Cumulative[i]) / FMath::Max(1.0, Cumulative[i + 1] - Cumulative[i]));
}

double APortMover::LimitAt(double Distance) const
{
	const double D = FMath::Fmod(Distance, Cumulative.Last());
	return Limits[FMath::Clamp(Algo::UpperBound(Cumulative, D) - 1, 0, Limits.Num() - 1)];
}

/** Where a sliding rail vehicle is at a given time. */
FBox APortMover::BoxAt(double Seconds) const
{
	const FBox Now = GetStaticMeshComponent()->Bounds.GetBox();
	return Now.ShiftBy(BaseLocation + Amplitude * FMath::Sin(FMath::Frac(Seconds / Period + Offset) * UE_DOUBLE_TWO_PI) - GetActorLocation());
}

/** Follow the road: keep a gap to the vehicle in front, slow down for bends, wait for the train. */
void APortMover::Drive(double Dt)
{
	const double Length = Cumulative.Last(), Nose = Travelled + Front;
	double Gap = 1e9, Ahead = 0;
	for (const TWeakObjectPtr<APortMover>& O : Others)
	{
		if (!O.IsValid()) { continue; }
		const double G = FMath::Max(0.0, FMath::Fmod(O->Travelled - Travelled + Length, Length) + O->Rear - Front);
		if (G < Gap) { Gap = G; Ahead = O->Speed; }
	}
	for (const double Entry : Entries)
	{
		const double Line = FMath::Fmod(Entry - 150.0 - Nose + 2 * Length, Length);
		if (Line > 6000.0) { continue; }
		bool bWait = Gap < Line + 2200.0 + Front - Rear && Ahead < 200.0;     // no room on the far side
		const double Time = GetWorld()->GetTimeSeconds();
		for (int32 i = 0; i < Trains.Num() && !bWait; ++i)
		{
			if (!Trains[i].IsValid()) { continue; }
			for (int32 k = 0; k < 15 && !bWait; ++k) { const FBox B = Trains[i]->BoxAt(Time + k); for (const FBox& C : Crossings) { bWait |= B.Max.X > C.Min.X - 200 && B.Min.X < C.Max.X + 200; } }
		}
		if (bWait && Line > Speed * Speed / 600.0 && Line < Gap) { Gap = Line + 250.0; Ahead = 0; }
	}
	const double Want = FMath::Max(30.0, LimitAt(Travelled + Speed * .3));
	const double Keep = FMath::Max(0.0, 300.0 + Speed * 1.2 + Speed * (Speed - Ahead) / (2 * FMath::Sqrt(100.0 * 160.0)));
	const double Pull = 100.0 * (1 - FMath::Pow(Speed / Want, 4.0) - FMath::Square(Keep / FMath::Max(Gap, 10.0)));
	Speed = FMath::Max(0.0, Speed + FMath::Max(-500.0, Pull) * Dt);
	Travelled = FMath::Fmod(Travelled + Speed * Dt, Length);
}

/** Both axles stay on the road, so the body turns the way a real one does. */
void APortMover::Place()
{
	const FVector A = At(Travelled + Front * .62), B = At(Travelled + Rear * .62), Along = A - B;
	if (Along.SizeSquared2D() < 1) { return; }
	SetActorLocationAndRotation(B + Along * (-Rear / FMath::Max(1.f, Front - Rear)), Along.Rotation());
}

void APortMover::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Motion == EPortMotion::None || Period <= 0.f) { return; }
	if (Motion == EPortMotion::Route)
	{
		if (Limits.Num() == 0) { return; }
		// traffic keeps running while hidden, so nobody is left standing on the crossing when a phase comes back
		for (double Left = FMath::Min(DeltaSeconds, 1.f); Left > 1e-5; Left -= .05) { Drive(FMath::Min(Left, .05)); }
		if (GetStaticMeshComponent()->IsVisible()) { Place(); }
		return;
	}
	if (!GetStaticMeshComponent()->IsVisible()) { return; }
	const double Wave = FMath::Sin(FMath::Frac(GetWorld()->GetTimeSeconds() / Period + Offset) * UE_DOUBLE_TWO_PI);
	if (Motion == EPortMotion::Slew) { SetActorRelativeRotation(BaseRotation + FRotator(0, Amplitude.Z * Wave, 0)); }
	else { SetActorRelativeLocation(BaseLocation + Amplitude * Wave); }
}

APortStack::APortStack()
{
	Stack = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Stack"));
	Stack->SetMobility(EComponentMobility::Movable);
	Stack->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RootComponent = Stack;
}

void APortStack::Fill(UStaticMesh* Mesh, const TArray<FTransform>& Boxes, int32 Seed)
{
	Stack->ClearInstances();
	Stack->SetStaticMesh(Mesh);
	Stack->InstancingRandomSeed = Seed;
	Stack->AddInstances(Boxes, false);
	Stack->MarkRenderStateDirty();
	MarkPackageDirty();
}

/** Adds up how many pixels the cursor moves while the middle button is held. Never swallows input. */
class FPortDrag : public IInputProcessor
{
public:
	FVector2D Moved = FVector2D::ZeroVector, Turned = FVector2D::ZeroVector, At = FVector2D(-1, -1);
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleMouseMoveEvent(FSlateApplication&, const FPointerEvent& E) override
	{
		At = FVector2D(E.GetScreenSpacePosition());
		if (E.IsMouseButtonDown(EKeys::MiddleMouseButton)) { Moved += FVector2D(E.GetCursorDelta()); }
		else if (E.IsMouseButtonDown(EKeys::RightMouseButton)) { Turned += FVector2D(E.GetCursorDelta()); }
		return false;
	}
};

APortRig::APortRig()
{
	PrimaryActorTick.bCanEverTick = true;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetFieldOfView(58.f);
	Camera->bConstrainAspectRatio = false;
	RootComponent = Camera;
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Found(TEXT("/Game/Port/Materials/M_Outline"));
	if (Found.Succeeded()) { Outline = Found.Object; }
}

void APortRig::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<APortSetup> It(GetWorld()); It; ++It) { Setup = *It; }
	for (TActorIterator<ALevelVariantSetsActor> It(GetWorld()); It; ++It) { Variants = *It; }
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It) { SunLight = *It; }
	if (!Setup || !Variants) { UE_LOG(LogPort, Error, TEXT("Missing PortSetup or variants actor in the level")); return; }
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		PC->bShowMouseCursor = true;
		Drag = MakeShared<FPortDrag>(); FSlateApplication::Get().RegisterInputPreProcessor(Drag);
		FInputModeGameAndUI Mode; Mode.SetHideCursorDuringCapture(false); PC->SetInputMode(Mode);
	}
	FindPlaces();
	SetPhase(0);
	Now = Goal; Now.Distance *= 1.25f;
	bShots = FParse::Param(FCommandLine::Get(), TEXT("PortShots"));
	ShotDir = FPaths::ProjectSavedDir() / TEXT("PortShots");
	FParse::Value(FCommandLine::Get(), TEXT("PortShotDir="), ShotDir);
	TArray<FString> Lines;
	if (bShots && FParse::Param(FCommandLine::Get(), TEXT("PortClose")) && FFileHelper::LoadFileToStringArray(Lines, *(FPaths::ProjectSavedDir() / TEXT("shots.txt"))))
	{
		for (const FString& L : Lines) { TArray<FString> W; L.ParseIntoArrayWS(W); if (W.Num() >= 8) { Extra.Add(W); } }
	}
	bKeys = FParse::Param(FCommandLine::Get(), TEXT("PortKeys"));
	bTour = FParse::Param(FCommandLine::Get(), TEXT("PortTour"));
	if (UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr) { const int32 L = S->GetOverallScalabilityLevel(); Quality = L >= 0 && L <= 3 ? L : 3; }
	if (GConfig) { int32 U = 0; if (GConfig->GetInt(TEXT("Port"), TEXT("Upscale"), U, GGameUserSettingsIni) && !bShots && !bKeys) { SetUpscale(U); } else { SetUpscale(0); } }
	bTraffic = FParse::Param(FCommandLine::Get(), TEXT("PortTraffic")); if (bTraffic) { SetPhase(5); SetArea(4); bAuto = false; }
	BuildUI();
}

void APortRig::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Drag.IsValid() && FSlateApplication::IsInitialized()) { FSlateApplication::Get().UnregisterInputPreProcessor(Drag); }
	Drag.Reset();
	if (UI.IsValid() && GEngine && GEngine->GameViewport) { GEngine->GameViewport->RemoveViewportWidgetContent(UI.ToSharedRef()); }
	UI.Reset();
	Super::EndPlay(Reason);
}

void APortRig::SetPhase(int32 Index)
{
	if (!Setup || !Variants) { return; }
	Phase = FMath::Clamp(Index, 0, Setup->PhaseNames.Num() - 1);
	if (!Variants->SwitchOnVariantByIndex(0, Phase)) { UE_LOG(LogPort, Error, TEXT("Could not switch to phase %d"), Phase + 1); }
	RefreshPlaces();
	SetArea(Area);
}

void APortRig::SetArea(int32 Index)
{
	if (!Setup) { return; }
	Area = FMath::Clamp(Index, 0, Setup->AreaNames.Num() - 1);
	Focus = INDEX_NONE; bFollow = false; MoveEase = TurnEase = ZoomEase = .55f;
	const int32 V = Phase * Setup->AreaNames.Num() + Area;
	if (Setup->Views.IsValidIndex(V)) { Goal = Setup->Views[V]; }
}

void APortRig::ZoomIn() { Goal.Distance = FMath::Clamp(Goal.Distance * 0.85f, 1500.f, 260000.f); ZoomEase = .22f; }
void APortRig::ZoomOut() { Goal.Distance = FMath::Clamp(Goal.Distance * 1.18f, 1500.f, 260000.f); ZoomEase = .22f; }
void APortRig::ToggleUI() { if (UI.IsValid()) { UI->SetVisibility(UI->GetVisibility() == EVisibility::Hidden ? EVisibility::SelfHitTestInvisible : EVisibility::Hidden); } }

int32 APortRig::Preparing() { return (int32)PipelineStateCache::NumActivePrecacheRequests(); }

/** Draws fewer pixels and rebuilds the full picture from earlier frames (Unreal's own TSR). Works on every graphics card. */
void APortRig::SetUpscale(int32 Level)
{
	static const float Percent[3] = { 100.f, 67.f, 50.f };
	Upscale = FMath::Clamp(Level, 0, 2);
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod"))) { V->Set(4, ECVF_SetByGameOverride); }
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) { V->Set(Percent[Upscale], ECVF_SetByGameOverride); }
	if (GConfig && !bShots && !bKeys) { GConfig->SetInt(TEXT("Port"), TEXT("Upscale"), Upscale, GGameUserSettingsIni); GConfig->Flush(false, GGameUserSettingsIni); }
	AutoTime = -3.f; AutoFrames = 0;
}

void APortRig::CycleUpscale() { bAuto = false; SetUpscale((Upscale + 1) % 3); }

void APortRig::SetQuality(int32 Level)
{
	Quality = FMath::Clamp(Level, 0, 3);
	if (UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		S->SetOverallScalabilityLevel(Quality); S->ApplyNonResolutionSettings();
		if (!GIsEditor && !bShots && !bKeys) { S->SaveSettings(); }
	}
	AutoTime = -3.f; AutoFrames = 0;                      // let the change settle before measuring again
}

void APortRig::CycleQuality() { bAuto = false; SetQuality(Quality == 0 ? 3 : Quality - 1); }

void APortRig::AutoQuality(float DeltaSeconds)
{
	if (Preparing() > 20) { AutoTime = -3.f; AutoFrames = 0; return; }   // first run: wait until the shaders are ready
	AutoTime += DeltaSeconds;
	if (AutoTime < 0.f) { return; }
	++AutoFrames;
	if (AutoTime < 4.f) { return; }
	const double Fps = AutoFrames / AutoTime; AutoTime = 0.f; AutoFrames = 0;
	if (AutoLast > 0 && Fps < AutoLast * 1.08) { SetQuality(Quality + 1); bAuto = false; }  // no gain: the limit is the screen, not the graphics card
	else if (Fps < 45 && Upscale < 2 && Quality > 0) { SetUpscale(Upscale + 1); }              // first try upscaling, it costs the least detail
	else if (Fps < 45 && Quality > 0) { AutoLast = Fps; SetQuality(Quality - 1); }
	else { AutoLast = 0; }
	FString Line = FString::Printf(TEXT("measured %.1f fps, quality now %d, auto %d\n"), Fps, Quality, bAuto ? 1 : 0);
	if (FParse::Param(FCommandLine::Get(), TEXT("PortAuto")))
	{
		Report += Line; FFileHelper::SaveStringToFile(Report, *(ShotDir / TEXT("auto.txt")));
		if (GetWorld()->GetTimeSeconds() > 60.f) { FPlatformMisc::RequestExit(true); }
	}
}

void APortRig::ToggleTour() { bTour = !bTour; TourTime = 0.f; }
void APortRig::Quit() { if (!GIsEditor && !bKeys) { FPlatformMisc::RequestExit(Preparing() > 0); } }   // never wait for background shader work

void APortRig::RunKeys(float DeltaSeconds)
{
	KeyTime += DeltaSeconds;
	// frame rate without and with something highlighted
	static double Fps[2][2] = {}; if (KeyTime > -1.3f && (KeyStep == 33 || KeyStep == 34)) { Fps[KeyStep - 33][0] += 1; Fps[KeyStep - 33][1] += DeltaSeconds; }
	if (KeyTime < (KeyStep < 0 ? 12.f : 0.7f)) { return; }
	KeyTime = 0.f;
	FSlateApplication& App = FSlateApplication::Get();
	auto Key = [&App](const FKey& K) { FKeyEvent E(K, FModifierKeysState(), App.GetUserIndexForKeyboard(), false, 0, 0); App.ProcessKeyDownEvent(E); App.ProcessKeyUpEvent(E); };
	auto Mouse = [&App](FVector2D At, const FKey& Button, float Wheel)
	{
		const TSet<FKey> None; TSet<FKey> Down; Down.Add(Button);
		App.ProcessMouseMoveEvent(FPointerEvent(0u, FSlateApplication::CursorPointerIndex, At, At - FVector2D(1, 0), None, EKeys::Invalid, 0.f, FModifierKeysState()));
		if (Wheel != 0.f) { App.ProcessMouseWheelOrGestureEvent(FPointerEvent(0u, FSlateApplication::CursorPointerIndex, At, At, None, EKeys::Invalid, Wheel, FModifierKeysState()), nullptr); return; }
		App.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0u, FSlateApplication::CursorPointerIndex, At, At, Down, Button, 0.f, FModifierKeysState()));
		App.ProcessMouseButtonUpEvent(FPointerEvent(0u, FSlateApplication::CursorPointerIndex, At, At, None, Button, 0.f, FModifierKeysState()));
	};
	auto Press = [&App](const FKey& Button, bool bDown, FVector2D At)
	{
		TSet<FKey> Held; if (bDown) { Held.Add(Button); }
		const FPointerEvent E(0u, FSlateApplication::CursorPointerIndex, At, At, Held, Button, 0.f, FModifierKeysState());
		if (bDown) { App.ProcessMouseButtonDownEvent(nullptr, E); } else { App.ProcessMouseButtonUpEvent(E); }
	};
	auto Centre = [](const TSharedPtr<SButton>& B) { return FVector2D(B->GetCachedGeometry().GetAbsolutePositionAtCoordinates(FVector2f(.5f, .5f))); };
	auto Check = [this](const FString& What, bool bOk) { KeyLog += FString::Printf(TEXT("%s %s\n"), bOk ? TEXT("PASS") : TEXT("FAIL"), *What); if (!bOk) { ++KeyFails; } };
	const FKey Digits[6] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six };
	const FVector2D Middle = UI.IsValid() ? FVector2D(UI->GetCachedGeometry().GetAbsolutePositionAtCoordinates(FVector2f(.6f, .45f))) : FVector2D(900, 500);
	// results of the previous step
	const int32 S = KeyStep;
	if (S >= 0 && S < 6) { Check(FString::Printf(TEXT("click phase %d"), S + 1), Phase == S); }
	else if (S >= 6 && S < 12) { Check(FString::Printf(TEXT("click area %s"), *Setup->AreaNames[S - 6]), Area == S - 6); }
	else if (S >= 12 && S < 18) { Check(FString::Printf(TEXT("key %d"), S - 11), Phase == S - 12); }
	else if (S == 18) { Check(TEXT("key Left"), Phase == 4); }
	else if (S == 19) { Check(TEXT("key Right"), Phase == 5); }
	else if (S == 20) { Check(TEXT("wheel in"), Goal.Distance < Before.Distance); }
	else if (S == 21) { Check(TEXT("wheel out"), Goal.Distance > Before.Distance); }
	else if (S == 22) { Check(TEXT("key H hides menu"), UI->GetVisibility() == EVisibility::Hidden); }
	else if (S == 23) { Check(TEXT("key H shows menu"), UI->GetVisibility() != EVisibility::Hidden); }
	else if (S == 24) { Check(TEXT("key T starts tour"), bTour); }
	else if (S == 25) { Check(TEXT("key T stops tour"), !bTour); }
	else if (S == 26) { Check(TEXT("key Q lowers quality"), Quality == 2); SetQuality(3); Key(EKeys::U); }
	else if (S == 27) { const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")); Check(FString::Printf(TEXT("key U turns upscaling on, %.0f%% of the pixels per side"), V ? V->GetFloat() : 0.f), Upscale == 1 && V && V->GetFloat() == 67.f); SetUpscale(0); }
	else if (S == 28)
	{
		const FVector D = Goal.Target - Before.Target;
		Check(FString::Printf(TEXT("middle-drag 240,60 px moves the view %.0f m, wanted about %.0f m"), D.Size2D() / 100, WantPan / 100), D.Size2D() > WantPan * .9 && D.Size2D() < WantPan * 1.1 && Goal.Rotation.Equals(Before.Rotation, .01f));
	}
	else if (S == 29) { Check(TEXT("view stays put after letting go"), Goal.Target.Equals(Before.Target, 1.0)); }
	else if (S == 31) { Check(TEXT("right-drag orbits"), !Goal.Rotation.Equals(Before.Rotation, .5f) && Goal.Target.Equals(Before.Target, 1.0)); }
	else if (S == 32) { Check(TEXT("area button returns after dragging"), Goal.Target.Equals(Setup->Views[Phase * Setup->AreaNames.Num() + 2].Target, 1.0)); }
	else if (S == 34) { Check(FString::Printf(TEXT("pointing highlights: %s"), Places.IsValidIndex(Hover) ? *Places[Hover].Name : TEXT("nothing")), Places.IsValidIndex(Hover) && Places[Hover].Name.StartsWith(TEXT("Warehouse"))); KeyLog += FString::Printf(TEXT("INFO %.0f fps plain, %.0f fps highlighted\n"), Fps[0][0] / FMath::Max(Fps[0][1], .001), Fps[1][0] / FMath::Max(Fps[1][1], .001)); }
	else if (S == 36) { Check(FString::Printf(TEXT("click zooms to it, %.0f m to %.0f m away"), TestDistance / 100, Now.Distance / 100), Focus != INDEX_NONE && Now.Distance < TestDistance * .7f && FVector::Dist(Now.Target, Places[Focus].Actor->GetStaticMeshComponent()->Bounds.Origin) < 300); }
	else if (S == 37)
	{
		int32 Hidden = 0, Moving = 0;
		for (TActorIterator<APortMover> It(GetWorld()); It; ++It) { if (It->GetStaticMeshComponent()->IsVisible()) { ++Moving; } else { ++Hidden; } }
		Check(FString::Printf(TEXT("phase 6 shows %d moving actors, %d hidden"), Moving, Hidden), Moving > 20 && Hidden > 20);
		KeyLog += FString::Printf(TEXT("DONE fails %d\n"), KeyFails); FFileHelper::SaveStringToFile(KeyLog, *(ShotDir / TEXT("keys.txt")));
		UE_LOG(LogPort, Display, TEXT("PORTKEYS\n%s"), *KeyLog); bKeys = false; FPlatformMisc::RequestExit(Preparing() > 0); return;
	}
	++KeyStep; const int32 N = KeyStep; Before = Goal;
	if (N < 6) { Mouse(Centre(PhaseButtons[N]), EKeys::LeftMouseButton, 0); }
	else if (N < 12) { Mouse(Centre(AreaButtons[N - 6]), EKeys::LeftMouseButton, 0); }
	else if (N < 18) { Key(Digits[N - 12]); }
	else if (N == 18) { Key(EKeys::Left); }
	else if (N == 19) { Key(EKeys::Right); }
	else if (N == 20) { Mouse(Middle, EKeys::Invalid, 1.f); }
	else if (N == 21) { Mouse(Middle, EKeys::Invalid, -1.f); }
	else if (N == 22 || N == 23) { Key(EKeys::H); }
	else if (N == 24 || N == 25) { Key(EKeys::T); }
	else if (N == 26) { SetQuality(3); Key(EKeys::Q); }
	else if (N == 27 || N == 30) { Press(N == 27 ? EKeys::MiddleMouseButton : EKeys::RightMouseButton, true, Middle); }
	else if (N == 28 || N == 31)
	{
		const FKey B = N == 28 ? EKeys::MiddleMouseButton : EKeys::RightMouseButton;
		int32 W = 0, HH = 0; Cast<APlayerController>(GetController())->GetViewportSize(W, HH);
		const double PerPixel = 2.0 * Now.Distance * FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView * .5f)) / FMath::Max(W, 1);
		const double Tilt = FMath::Max(.35, FMath::Abs(FMath::Sin(FMath::DegreesToRadians(Now.Rotation.Pitch))));
		WantPan = FVector2D(240, 60 / Tilt).Size() * PerPixel;
		TSet<FKey> Down; Down.Add(B); const FVector2D To = Middle + FVector2D(240, 60);
		App.ProcessMouseMoveEvent(FPointerEvent(0u, FSlateApplication::CursorPointerIndex, To, Middle, Down, EKeys::Invalid, 0.f, FModifierKeysState()));
		KeyTime = .4f;
	}
	else if (N == 33) { SetPhase(5); SetArea(0); KeyTime = -3.f; }
	else if (N == 34)
	{
		APlayerController* PC = Cast<APlayerController>(GetController()); int32 W = 0, HH = 0; PC->GetViewportSize(W, HH); double Best = 1e9;
		for (const FPortPlace& P : Places)
		{
			FVector2D Q; if (!P.Name.StartsWith(TEXT("Warehouse")) || !P.Actor->GetStaticMeshComponent()->IsVisible() || !PC->ProjectWorldLocationToScreen(P.Actor->GetStaticMeshComponent()->Bounds.Origin, Q)) { continue; }
			const FVector2D F(Q.X / W, Q.Y / HH); const double D = (F - FVector2D(.55, .5)).Size();
			if (D < Best) { Best = D; TestAt = FVector2D(UI->GetCachedGeometry().GetAbsolutePositionAtCoordinates(FVector2f(F))); }
		}
		const TSet<FKey> None; App.ProcessMouseMoveEvent(FPointerEvent(0u, FSlateApplication::CursorPointerIndex, TestAt, TestAt - FVector2D(1, 0), None, EKeys::Invalid, 0.f, FModifierKeysState())); KeyTime = -2.f;
	}
	else if (N == 35) { FScreenshotRequest::RequestScreenshot(ShotDir / TEXT("hover.png"), true, false); }
	else if (N == 36) { TestDistance = Now.Distance; Mouse(TestAt, EKeys::LeftMouseButton, 0); KeyTime = -2.5f; }
	else if (N == 37) { FScreenshotRequest::RequestScreenshot(ShotDir / TEXT("focus.png"), true, false); }
	else if (N == 29) { Press(EKeys::MiddleMouseButton, false, Middle); }
	else if (N == 32) { Press(EKeys::RightMouseButton, false, Middle); Mouse(Centre(AreaButtons[2]), EKeys::LeftMouseButton, 0); }
}

/** -PortTraffic: watch phase 6 for one full train cycle and report every vehicle that touches another, or turns abruptly. */
void APortRig::RunTraffic(float DeltaSeconds)
{
	TrafficTime += DeltaSeconds;
	TArray<TPair<APortMover*, TArray<FVector2D>>> All;
	for (TActorIterator<APortMover> It(GetWorld()); It; ++It)
	{
		if ((It->Motion != EPortMotion::Route && !It->bTrain) || !It->GetStaticMeshComponent()->IsVisible()) { continue; }
		const FBox B = It->GetStaticMeshComponent()->GetStaticMesh()->GetBoundingBox(); const FTransform T = It->GetActorTransform(); TArray<FVector2D> P;
		for (const FVector& C : { FVector(B.Min.X, B.Min.Y, 0), FVector(B.Max.X, B.Min.Y, 0), FVector(B.Max.X, B.Max.Y, 0), FVector(B.Min.X, B.Max.Y, 0) }) { P.Add(FVector2D(T.TransformPosition(C))); }
		All.Emplace(*It, P);
		const double Yaw = It->GetActorRotation().Yaw; if (const double* L = LastYaw.Find(*It)) { if (DeltaSeconds < .05f) { WorstTurn = FMath::Max(WorstTurn, FMath::Abs(FMath::FindDeltaAngleDegrees(*L, Yaw)) / FMath::Max(DeltaSeconds, .002f)); } } LastYaw.Add(*It, Yaw);
	}
	auto Apart = [](const TArray<FVector2D>& A, const TArray<FVector2D>& B)
	{
		for (int32 k = 0; k < 4; ++k)
		{
			const TArray<FVector2D>& S = k < 2 ? A : B; const FVector2D E = S[(k & 1) + 1] - S[k & 1], N(-E.Y, E.X); double A0 = 1e18, A1 = -1e18, B0 = 1e18, B1 = -1e18;
			for (const FVector2D& Q : A) { const double V = Q | N; A0 = FMath::Min(A0, V); A1 = FMath::Max(A1, V); }
			for (const FVector2D& Q : B) { const double V = Q | N; B0 = FMath::Min(B0, V); B1 = FMath::Max(B1, V); }
			if (A1 < B0 || B1 < A0) { return true; }
		}
		return false;
	};
	for (int32 i = 0; i < All.Num(); ++i) { for (int32 j = i + 1; j < All.Num(); ++j) { if (!(All[i].Key->bTrain && All[j].Key->bTrain) && !Apart(All[i].Value, All[j].Value)) { ++Clashes.FindOrAdd(All[i].Key->GetName() + TEXT(" / ") + All[j].Key->GetName()); } } }
	static const double Shots[4] = { 100, 112, 124, 142 };
	if (TrafficShot < 4 && TrafficTime > Shots[TrafficShot]) { FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("traffic%d.png"), TrafficShot), true, false); ++TrafficShot; }
	if (TrafficTime < 240) { return; }
	FString Out = FString::Printf(TEXT("%d vehicles, %d clashes, fastest turn %.0f degrees a second\n"), All.Num(), Clashes.Num(), WorstTurn);
	for (const auto& C : Clashes) { Out += FString::Printf(TEXT("%s for %d frames\n"), *C.Key, C.Value); }
	FFileHelper::SaveStringToFile(Out, *(ShotDir / TEXT("traffic.txt"))); bTraffic = false; FPlatformMisc::RequestExit(false);
}

void APortRig::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);
	Input->BindKey(EKeys::One, IE_Pressed, this, &APortRig::Key1);
	Input->BindKey(EKeys::Two, IE_Pressed, this, &APortRig::Key2);
	Input->BindKey(EKeys::Three, IE_Pressed, this, &APortRig::Key3);
	Input->BindKey(EKeys::Four, IE_Pressed, this, &APortRig::Key4);
	Input->BindKey(EKeys::Five, IE_Pressed, this, &APortRig::Key5);
	Input->BindKey(EKeys::Six, IE_Pressed, this, &APortRig::Key6);
	Input->BindKey(EKeys::Right, IE_Pressed, this, &APortRig::NextPhase);
	Input->BindKey(EKeys::Left, IE_Pressed, this, &APortRig::PrevPhase);
	Input->BindKey(EKeys::MouseScrollUp, IE_Pressed, this, &APortRig::ZoomIn);
	Input->BindKey(EKeys::MouseScrollDown, IE_Pressed, this, &APortRig::ZoomOut);
	Input->BindKey(EKeys::U, IE_Pressed, this, &APortRig::CycleUpscale);
	Input->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &APortRig::ClickPlace);
	Input->BindKey(EKeys::H, IE_Pressed, this, &APortRig::ToggleUI);
	Input->BindKey(EKeys::Q, IE_Pressed, this, &APortRig::CycleQuality);
	Input->BindKey(EKeys::T, IE_Pressed, this, &APortRig::ToggleTour);
	Input->BindKey(EKeys::Escape, IE_Pressed, this, &APortRig::Quit);
}

/** Critically damped easing: every move starts and stops gently, and an interrupted move carries on without a jerk. */
void APortRig::MoveCamera(float DeltaSeconds)
{
	const float Dt = FMath::Min(DeltaSeconds, .05f);
	if (bFollow && Places.IsValidIndex(Focus) && Places[Focus].Actor.IsValid())
	{
		const FVector C = Places[Focus].Actor->GetStaticMeshComponent()->Bounds.Origin; Goal.Target.X = C.X; Goal.Target.Y = C.Y;
	}
	FMath::CriticallyDampedSmoothing(Now.Target, MoveSpeed, Goal.Target, FVector::ZeroVector, Dt, MoveEase);
	double Yaw = Now.Rotation.Yaw, Pitch = Now.Rotation.Pitch, Zoom = FMath::Loge(FMath::Max(Now.Distance, 100.f));
	FMath::CriticallyDampedSmoothing(Yaw, YawSpeed, Yaw + FMath::FindDeltaAngleDegrees(Yaw, (double)Goal.Rotation.Yaw), 0.0, Dt, TurnEase);
	FMath::CriticallyDampedSmoothing(Pitch, PitchSpeed, (double)Goal.Rotation.Pitch, 0.0, Dt, TurnEase);
	FMath::CriticallyDampedSmoothing(Zoom, ZoomSpeed, (double)FMath::Loge(FMath::Max(Goal.Distance, 100.f)), 0.0, Dt, ZoomEase);
	Now.Rotation = FRotator(Pitch, Yaw, 0); Now.Distance = FMath::Exp(Zoom);
	auto Fade = [&](TArray<float>& Glow, const TArray<TSharedPtr<SButton>>& B) { for (int32 k = 0; k < Glow.Num() && k < B.Num(); ++k) { Glow[k] = FMath::FInterpTo(Glow[k], B[k]->IsHovered() ? 1.f : 0.f, Dt, 14.f); } };
	Fade(PhaseGlow, PhaseButtons); Fade(AreaGlow, AreaButtons);
}

void APortRig::FindPlaces()
{
	struct FKind { const TCHAR* Mesh; const TCHAR* Name; bool bNumber; };
	static const FKind Kinds[] = {
		{ TEXT("SM_Warehouse_"), TEXT("Warehouse"), true }, { TEXT("SM_Operations_"), TEXT("Operations centre"), false }, { TEXT("SM_Gate_"), TEXT("Main gate"), false },
		{ TEXT("SM_SiteOffices"), TEXT("Site offices"), false }, { TEXT("SM_BatchPlant"), TEXT("Concrete batching plant"), false }, { TEXT("SM_RebarYard"), TEXT("Rebar yard"), false },
		{ TEXT("SM_STS_Frame"), TEXT("Quay crane"), true }, { TEXT("SM_STS_Stage"), TEXT("Quay crane"), true }, { TEXT("SM_RTG_Frame"), TEXT("Yard crane"), false }, { TEXT("SM_TowerCrane_"), TEXT("Tower crane"), false },
		{ TEXT("SM_CrawlerCrane_"), TEXT("Crawler crane"), false }, { TEXT("SM_PilingRig"), TEXT("Piling rig"), false }, { TEXT("SM_ContainerShip"), TEXT("Container ship"), false },
		{ TEXT("SM_Dredger"), TEXT("Dredger"), false }, { TEXT("SM_SupportShip"), TEXT("Support ship"), false }, { TEXT("SM_House"), TEXT("House"), false }, { TEXT("SM_Apartment"), TEXT("Apartments"), false } };
	TMap<FString, TArray<int32>> Spots;
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			const UStaticMesh* Mesh = It->GetStaticMeshComponent()->GetStaticMesh();
			if (!Mesh) { continue; }
			for (const FKind& K : Kinds)
			{
				if (!Mesh->GetName().StartsWith(K.Mesh)) { continue; }
				const int32 X = FMath::RoundToInt(It->GetActorLocation().X / 3000.0);
				if (Pass == 0) { if (K.bNumber) { Spots.FindOrAdd(K.Name).AddUnique(X); } break; }
				FPortPlace P; P.Actor = *It; P.Name = K.Name;
				if (K.bNumber) { P.Name += FString::Printf(TEXT(" %d"), Spots[K.Name].IndexOfByKey(X) + 1); }
				Places.Add(P); break;
			}
		}
		if (Pass == 0) { for (auto& S : Spots) { S.Value.Sort(); } }
	}
}

/** Only what this phase shows can be pointed at. */
void APortRig::RefreshPlaces()
{
	Highlight(INDEX_NONE);
	for (const FPortPlace& P : Places)
	{
		if (!P.Actor.IsValid()) { continue; }
		UStaticMeshComponent* C = P.Actor->GetStaticMeshComponent();
		C->SetCollisionResponseToAllChannels(ECR_Ignore); C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		C->SetCollisionEnabled(C->IsVisible() ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	}
}

void APortRig::Highlight(int32 Place)
{
	if (Place == Hover) { return; }
	auto Mark = [this](int32 Index, bool bOn)
	{
		if (!Places.IsValidIndex(Index) || !Places[Index].Actor.IsValid()) { return; }
		AActor* Top = Places[Index].Actor.Get(); while (AActor* Up = Top->GetAttachParentActor()) { Top = Up; }
		TArray<AActor*> All; Top->GetAttachedActors(All, true, true); All.Add(Top);
		for (AActor* A : All) { TInlineComponentArray<UStaticMeshComponent*> Cs(A); for (UStaticMeshComponent* C : Cs) { C->SetRenderCustomDepth(bOn); } }
	};
	Mark(Hover, false); Hover = Place; Mark(Hover, true);
	Camera->PostProcessSettings.WeightedBlendables.Array.Reset();
	if (Hover != INDEX_NONE && Outline) { Camera->PostProcessSettings.AddBlendable(Outline, 1.f); }
}

bool APortRig::CursorPixel(FVector2D& Pixel, FVector2D& Local) const
{
	const TSharedPtr<SWidget> View = UI;
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!View.IsValid() || !PC || !Drag.IsValid() || Drag->At.X < 0) { return false; }
	const FGeometry& G = View->GetCachedGeometry(); const FVector2D Size(G.GetLocalSize());
	if (Size.X < 1 || Size.Y < 1 || !G.IsUnderLocation(Drag->At)) { return false; }
	Local = FVector2D(G.AbsoluteToLocal(Drag->At)); int32 W = 0, HH = 0; PC->GetViewportSize(W, HH);
	Pixel = FVector2D(Local.X / Size.X * W, Local.Y / Size.Y * HH); return true;
}

void APortRig::UpdateHover()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	FVector2D Pixel = FVector2D::ZeroVector, Local = FVector2D::ZeroVector; int32 Found = INDEX_NONE;
	bool bFree = PC && UI.IsValid() && UI->GetVisibility() != EVisibility::Hidden && CursorPixel(Pixel, Local) && !PC->IsInputKeyDown(EKeys::MiddleMouseButton) && !PC->IsInputKeyDown(EKeys::RightMouseButton);
	for (const auto& B : PhaseButtons) { bFree = bFree && !B->GetCachedGeometry().IsUnderLocation(Drag->At); }
	for (const auto& B : AreaButtons) { bFree = bFree && !B->GetCachedGeometry().IsUnderLocation(Drag->At); }
	if (bFree)
	{
		LabelAt = Local;
		// straight under the cursor first, then a small ring, so thin crane legs are easy to catch
		for (int32 i = 0; i < 9 && Found == INDEX_NONE; ++i)
		{
			const FVector2D Q = Pixel + (i ? FVector2D(FMath::Cos(i * PI / 4), FMath::Sin(i * PI / 4)) * 9.0 : FVector2D::ZeroVector);
			FVector From, Dir; FHitResult Hit; FCollisionQueryParams Params(FName(TEXT("PortHover")), true);
			if (PC->DeprojectScreenPositionToWorld(Q.X, Q.Y, From, Dir) && GetWorld()->LineTraceSingleByChannel(Hit, From, From + Dir * 400000.0, ECC_Visibility, Params))
			{
				Found = Places.IndexOfByPredicate([&Hit](const FPortPlace& P) { return P.Actor.Get() == Hit.GetActor(); });
			}
		}
	}
	Highlight(Found);
}

void APortRig::ClickPlace() { if (Places.IsValidIndex(Hover)) { FocusPlace(Hover); } }

void APortRig::FocusPlace(int32 Place)
{
	if (!Places[Place].Actor.IsValid()) { return; }
	const FBoxSphereBounds B = Places[Place].Actor->GetStaticMeshComponent()->Bounds;
	Focus = Place; bFollow = true; bTour = false; MoveEase = TurnEase = ZoomEase = .6f;
	Goal.Target = B.Origin; Goal.Distance = FMath::Clamp(B.SphereRadius * 1.75f, 2200.f, 60000.f);
	Goal.Rotation.Pitch = FMath::Clamp(Goal.Rotation.Pitch, -20.f, -11.f);
}

void APortRig::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Setup) { return; }
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (PC && Drag.IsValid() && PC->IsInputKeyDown(EKeys::MiddleMouseButton))
	{
		// hold and drag: the ground follows the cursor
		bPanning = true; const double DX = Drag->Moved.X, DY = -Drag->Moved.Y; Drag->Moved = FVector2D::ZeroVector;
		const float Fov = Camera->FieldOfView; int32 W = 0, HH = 0; PC->GetViewportSize(W, HH);
		const double PerPixel = 2.0 * Now.Distance * FMath::Tan(FMath::DegreesToRadians(Fov * .5f)) / FMath::Max(W, 1);
		const FRotator Flat(0, Now.Rotation.Yaw, 0);
		const double Tilt = FMath::Max(.35, FMath::Abs(FMath::Sin(FMath::DegreesToRadians(Now.Rotation.Pitch))));
		const FVector Old = Goal.Target;
		FVector To = Old - (FRotationMatrix(Flat).GetUnitAxis(EAxis::Y) * DX + Flat.Vector() * (DY / Tilt)) * PerPixel;
		To.X = FMath::Clamp(To.X, -80000.0, 80000.0); To.Y = FMath::Clamp(To.Y, -58000.0, 45000.0);
		Goal.Target = To; MoveEase = .07f;
		if (DX != 0 || DY != 0) { bTour = false; bFollow = false; }
	}
	else { bPanning = false; if (Drag.IsValid()) { Drag->Moved = FVector2D::ZeroVector; } }
	if (PC && !bPanning && PC->IsInputKeyDown(EKeys::RightMouseButton))
	{
		const FVector2D T = Drag.IsValid() ? Drag->Turned : FVector2D::ZeroVector;
		Goal.Rotation.Yaw += T.X * .16f; TurnEase = .13f;
		Goal.Rotation.Pitch = FMath::Clamp(Goal.Rotation.Pitch - T.Y * .16f, -85.f, 25.f);
	}
	if (bTour)
	{
		TourTime += DeltaSeconds; Goal.Rotation.Yaw += DeltaSeconds * 1.6f;
		if (TourTime > 9.f)
		{
			TourTime = 0.f; const int32 A = Area + 1, Areas = Setup->AreaNames.Num();
			if (A >= Areas) { Area = 0; SetPhase((Phase + 1) % Setup->PhaseNames.Num()); } else { SetArea(A); }
		}
	}
	if (Drag.IsValid()) { Drag->Turned = FVector2D::ZeroVector; }
	MoveCamera(DeltaSeconds);
	if (!bShots) { UpdateHover(); }
	if (SunLight)
	{
		Now.Sun = FMath::RInterpTo(Now.Sun, Goal.Sun, DeltaSeconds, 2.2f);
		if (Now.Sun.Equals(Goal.Sun, .02f)) { Now.Sun = Goal.Sun; }            // settle, so shadows can be cached
		if (!SunLight->GetActorRotation().Equals(Now.Sun, .001f)) { SunLight->SetActorRotation(Now.Sun); }
	}
	if (!bFixed)
	{
		FVector Eye = Now.Target - Now.Rotation.Vector() * Now.Distance;
		Eye.Z = FMath::Max(Eye.Z, 560.0);                 // never below head height on the quay
		SetActorLocationAndRotation(Eye, Now.Rotation);
	}
	if (bShots) { RunShots(DeltaSeconds); }
	if (bKeys) { RunKeys(DeltaSeconds); }
	if (bTraffic) { RunTraffic(DeltaSeconds); }
	if (bAuto && !bShots && !bKeys && !GIsEditor) { AutoQuality(DeltaSeconds); }
}

void APortRig::RunShots(float DeltaSeconds)
{
	ShotTime += DeltaSeconds; FrameSum += DeltaSeconds; ++FrameCount;
	if (ShotTime > 1.5f && ShotTime < 50.f) { ShotSum += DeltaSeconds; ++ShotFrames; }
	const int32 Count = Extra.Num() ? Extra.Num() : Setup->Views.Num();
	if (Shot < 0) { if (ShotTime < 25.f) { return; } FrameSum = 0; FrameCount = 0; }
	else if (ShotTime < 3.0f) { return; }
	if (Shot >= 0 && ShotTime < 100.f)
	{
		const FString Name = Extra.Num() ? Extra[Shot][0] : FString::Printf(TEXT("p%d_a%d"), Phase + 1, Area);
		FScreenshotRequest::RequestScreenshot(ShotDir / Name + TEXT(".png"), !Extra.Num(), false);
		Report += FString::Printf(TEXT("%s %.1f fps\n"), *Name, ShotFrames / FMath::Max(0.001, ShotSum));
		UE_LOG(LogPort, Display, TEXT("PORTSHOT %s %.1f fps"), *Name, ShotFrames / FMath::Max(0.001, ShotSum));
		ShotTime = 100.f; return;                       // give the request two frames
	}
	if (Shot >= 0 && ShotTime < 100.5f) { return; }
	if (++Shot >= Count)
	{
		UE_LOG(LogPort, Display, TEXT("PORTSHOTS DONE %d views, average %.1f fps"), Count, FrameCount / FMath::Max(0.01, FrameSum));
		FFileHelper::SaveStringToFile(Report + FString::Printf(TEXT("average %.1f fps\n"), FrameCount / FMath::Max(0.01, FrameSum)), *(ShotDir / TEXT("report.txt")));
		FPlatformMisc::RequestExit(false); bShots = false; return;
	}
	ShotSum = 0; ShotFrames = 0;
	if (Extra.Num())
	{
		const TArray<FString>& W = Extra[Shot]; auto F = [&W](int32 i) { return FCString::Atod(*W[i]); };
		Area = 1; SetPhase(FCString::Atoi(*W[1]) - 1); bFixed = true; Camera->SetFieldOfView(F(7));
		if (W.Num() > 8) { Goal.Sun = FRotator(-24, F(8), 0); }
		Now.Sun = Goal.Sun;
		SetActorLocationAndRotation(FVector(F(2), F(3), F(4)), FRotator(F(5), F(6), 0)); ShotTime = 0.f; return;
	}
	Area = Shot % Setup->AreaNames.Num();
	SetPhase(Shot / Setup->AreaNames.Num());
	Now = Goal; ShotTime = 0.f;
}

void APortRig::BuildUI()
{
	if (!GEngine || !GEngine->GameViewport) { return; }
	const FLinearColor Blue = FLinearColor::FromSRGBColor(FColor(16, 86, 196)), Navy = FLinearColor::FromSRGBColor(FColor(9, 42, 102)), Ice = FLinearColor::FromSRGBColor(FColor(205, 224, 252));
	const FLinearColor Panel = Navy.CopyWithNewOpacity(.62f), Title = Blue.CopyWithNewOpacity(.94f);
	Round = MakeShared<FSlateRoundedBoxBrush>(FLinearColor::White, 6.f); RoundBig = MakeShared<FSlateRoundedBoxBrush>(FLinearColor::White, 10.f);
	const FSlateBrush* Button = Round.Get(); const FSlateBrush* Card = RoundBig.Get();
	PhaseGlow.Init(0.f, Setup->PhaseNames.Num()); AreaGlow.Init(0.f, Setup->AreaNames.Num());
	auto Back = [Blue, Ice](bool bOn, float Glow) { return FSlateColor(bOn ? FMath::Lerp(Blue, Blue * 1.25f, Glow).CopyWithNewOpacity(1.f) : FMath::Lerp(FLinearColor(1, 1, 1, .96f), Ice, Glow)); };
	auto Ink = [Blue](bool bOn) { return FSlateColor(bOn ? FLinearColor::White : Blue); };
	auto Font = [](int32 Size, bool bBold) { return FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size); };
	auto Label = [&](const FString& Text, TFunction<FSlateColor()> Colour)
	{
		return SNew(STextBlock).Text(FText::FromString(Text)).Font(Font(12, true)).ColorAndOpacity_Lambda([Colour]() { return Colour(); }).Justification(ETextJustify::Center);
	};
	TSharedRef<SHorizontalBox> Phases = SNew(SHorizontalBox);
	for (int32 i = 0; i < Setup->PhaseNames.Num(); ++i)
	{
		Phases->AddSlot().AutoWidth().Padding(4, 0)
		[
			SAssignNew(PhaseButtons.AddDefaulted_GetRef(), SButton).IsFocusable(false).ContentPadding(FMargin(0)).ButtonStyle(FCoreStyle::Get(), "NoBorder").OnClicked_Lambda([this, i]() { bTour = false; SetPhase(i); return FReply::Handled(); })
			[ SNew(SBorder).BorderImage(Button).Padding(FMargin(14, 9)).BorderBackgroundColor_Lambda([this, i, Back]() { return Back(Phase == i, PhaseGlow[i]); }) [ Label(FString::Printf(TEXT("%d  %s"), i + 1, *Setup->PhaseNames[i]), [this, i, Ink]() { return Ink(Phase == i); }) ] ]
		];
	}
	TSharedRef<SVerticalBox> Areas = SNew(SVerticalBox);
	for (int32 i = 0; i < Setup->AreaNames.Num(); ++i)
	{
		Areas->AddSlot().AutoHeight().Padding(0, 3)
		[
			SAssignNew(AreaButtons.AddDefaulted_GetRef(), SButton).IsFocusable(false).ContentPadding(FMargin(0)).ButtonStyle(FCoreStyle::Get(), "NoBorder").HAlign(HAlign_Fill).OnClicked_Lambda([this, i]() { bTour = false; SetArea(i); return FReply::Handled(); })
			[ SNew(SBorder).BorderImage(Button).Padding(FMargin(14, 9)).BorderBackgroundColor_Lambda([this, i, Back]() { return Back(Area == i && Focus == INDEX_NONE, AreaGlow[i]); }) [ Label(Setup->AreaNames[i], [this, i, Ink]() { return Ink(Area == i && Focus == INDEX_NONE); }) ] ]
		];
	}
	TSharedRef<SOverlay> Root = SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(28)
		[
			SNew(SBorder).BorderImage(Card).BorderBackgroundColor(Title).Padding(FMargin(18, 12))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight() [ SNew(STextBlock).Font(Font(26, true)).ColorAndOpacity(FLinearColor::White).Text_Lambda([this]() { return FText::FromString(Setup->PhaseNames[Phase]); }) ]
				+ SVerticalBox::Slot().AutoHeight() [ SNew(STextBlock).Font(Font(14, true)).ColorAndOpacity(Ice).Text_Lambda([this]() { return FText::FromString(Places.IsValidIndex(Focus) ? Places[Focus].Name : Setup->AreaNames[Area]); }) ]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(28)
		[ SNew(STextBlock).Font(Font(10, false)).ShadowOffset(FVector2D(1, 1)).ColorAndOpacity(FLinearColor(1, 1, 1, .85f)).Text_Lambda([this]() { static const TCHAR* N[4] = { TEXT("low"), TEXT("medium"), TEXT("high"), TEXT("best") }; return FText::FromString(FString::Printf(TEXT("Click a building to zoom in    Right-drag to orbit    Middle-drag to move    Wheel to zoom    1-6 for phases    Left / Right to step    T plays the tour    H hides the menu    Q quality: %s    U upscaling: %s    Esc quits"), N[FMath::Clamp(Quality, 0, 3)], Upscale == 0 ? TEXT("off") : Upscale == 1 ? TEXT("balanced") : TEXT("fast"))); }) ]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(28)
		[
			SNew(SBorder).BorderImage(Card).BorderBackgroundColor(Panel).Padding(FMargin(16, 10)).Visibility_Lambda([this]() { return Preparing() > 20 ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[ SNew(STextBlock).Font(Font(13, true)).ColorAndOpacity(FLinearColor::White).Text_Lambda([this]() { return FText::FromString(FString::Printf(TEXT("Preparing graphics for this PC. First run only, %d left."), Preparing())); }) ]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(28, 0)
		[ SNew(SBorder).BorderImage(Card).BorderBackgroundColor(Panel).Padding(FMargin(10, 8)) [ Areas ] ]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 28)
		[ SNew(SBorder).BorderImage(Card).BorderBackgroundColor(Panel).Padding(FMargin(6, 6)) [ Phases ] ];
	Root->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top)
	[
		SNew(SBorder).BorderImage(Button).BorderBackgroundColor(FLinearColor(1, 1, 1, .97f)).Padding(FMargin(12, 7)).Visibility_Lambda([this]() { return Hover != INDEX_NONE ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
		.RenderTransform_Lambda([this]() { return TOptional<FSlateRenderTransform>(FSlateRenderTransform(LabelAt + FVector2D(20, 18))); })
		[ SNew(STextBlock).Font(Font(12, true)).ColorAndOpacity(Blue).Text_Lambda([this]() { return FText::FromString(Places.IsValidIndex(Hover) ? Places[Hover].Name : FString()); }) ]
	];
	UI = Root;
	GEngine->GameViewport->AddViewportWidgetContent(Root, 10);
}

APortGameMode::APortGameMode()
{
	DefaultPawnClass = APortRig::StaticClass();
}
