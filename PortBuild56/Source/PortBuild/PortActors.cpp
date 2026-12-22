#include "PortActors.h"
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
#include "Framework/Application/SlateApplication.h"
#include "HAL/PlatformMisc.h"
#include "LevelVariantSetsActor.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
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
	double Sum = 0;
	for (int32 i = 0; i < Points.Num(); ++i)
	{
		if (i > 0) { Sum += FVector::Dist(Points[i - 1], Points[i]); }
		Cumulative.Add(Sum);
	}
}

void APortMover::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Motion == EPortMotion::None || Period <= 0.f || !GetStaticMeshComponent()->IsVisible()) { return; }
	const double T = FMath::Frac(GetWorld()->GetTimeSeconds() / Period + Offset);
	if (Motion == EPortMotion::Route)
	{
		if (Points.Num() < 2) { return; }
		const double D = T * Cumulative.Last();
		int32 i = 0;
		while (i < Points.Num() - 2 && D >= Cumulative[i + 1]) { ++i; }
		const double Len = FMath::Max(1.0, Cumulative[i + 1] - Cumulative[i]);
		const FRotator Want = (Points[i + 1] - Points[i]).Rotation();
		SetActorLocationAndRotation(FMath::Lerp(Points[i], Points[i + 1], (D - Cumulative[i]) / Len), FMath::RInterpTo(GetActorRotation(), Want, DeltaSeconds, 2.5f));
		return;
	}
	const double Wave = FMath::Sin(T * UE_DOUBLE_TWO_PI);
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

APortRig::APortRig()
{
	PrimaryActorTick.bCanEverTick = true;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetFieldOfView(58.f);
	Camera->bConstrainAspectRatio = false;
	RootComponent = Camera;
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
		FInputModeGameAndUI Mode; Mode.SetHideCursorDuringCapture(false); PC->SetInputMode(Mode);
	}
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
	BuildUI();
}

void APortRig::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UI.IsValid() && GEngine && GEngine->GameViewport) { GEngine->GameViewport->RemoveViewportWidgetContent(UI.ToSharedRef()); }
	UI.Reset();
	Super::EndPlay(Reason);
}

void APortRig::SetPhase(int32 Index)
{
	if (!Setup || !Variants) { return; }
	Phase = FMath::Clamp(Index, 0, Setup->PhaseNames.Num() - 1);
	if (!Variants->SwitchOnVariantByIndex(0, Phase)) { UE_LOG(LogPort, Error, TEXT("Could not switch to phase %d"), Phase + 1); }
	SetArea(Area);
}

void APortRig::SetArea(int32 Index)
{
	if (!Setup) { return; }
	Area = FMath::Clamp(Index, 0, Setup->AreaNames.Num() - 1);
	const int32 V = Phase * Setup->AreaNames.Num() + Area;
	if (Setup->Views.IsValidIndex(V)) { Goal = Setup->Views[V]; }
}

void APortRig::ZoomIn() { Goal.Distance = FMath::Clamp(Goal.Distance * 0.85f, 1500.f, 260000.f); }
void APortRig::ZoomOut() { Goal.Distance = FMath::Clamp(Goal.Distance * 1.18f, 1500.f, 260000.f); }
void APortRig::ToggleUI() { if (UI.IsValid()) { UI->SetVisibility(UI->GetVisibility() == EVisibility::Hidden ? EVisibility::SelfHitTestInvisible : EVisibility::Hidden); } }

int32 APortRig::Preparing() { return (int32)PipelineStateCache::NumActivePrecacheRequests(); }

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
	else if (S == 26) { Check(TEXT("key Q lowers quality"), Quality == 2); SetQuality(3); }
	else if (S == 27)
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
	Input->BindKey(EKeys::H, IE_Pressed, this, &APortRig::ToggleUI);
	Input->BindKey(EKeys::Q, IE_Pressed, this, &APortRig::CycleQuality);
	Input->BindKey(EKeys::T, IE_Pressed, this, &APortRig::ToggleTour);
	Input->BindKey(EKeys::Escape, IE_Pressed, this, &APortRig::Quit);
}

void APortRig::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Setup) { return; }
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (PC && PC->IsInputKeyDown(EKeys::RightMouseButton))
	{
		float DX = 0, DY = 0; PC->GetInputMouseDelta(DX, DY);
		Goal.Rotation.Yaw += DX * 2.5f;
		Goal.Rotation.Pitch = FMath::Clamp(Goal.Rotation.Pitch + DY * 2.5f, -85.f, 25.f);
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
	Now.Target = FMath::VInterpTo(Now.Target, Goal.Target, DeltaSeconds, 2.6f);
	Now.Rotation = FMath::RInterpTo(Now.Rotation, Goal.Rotation, DeltaSeconds, 3.2f);
	Now.Distance = FMath::FInterpTo(Now.Distance, Goal.Distance, DeltaSeconds, 2.6f);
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
	const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
	const FLinearColor Panel(.012f, .022f, .032f, .82f), Idle(.10f, .15f, .20f, 1.f), Active(.85f, .36f, .03f, 1.f);
	auto Font = [](int32 Size, bool bBold) { return FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size); };
	auto Label = [&](const FString& Text)
	{
		return SNew(STextBlock).Text(FText::FromString(Text)).Font(Font(12, true)).ColorAndOpacity(FLinearColor::White).Justification(ETextJustify::Center);
	};
	TSharedRef<SHorizontalBox> Phases = SNew(SHorizontalBox);
	for (int32 i = 0; i < Setup->PhaseNames.Num(); ++i)
	{
		Phases->AddSlot().AutoWidth().Padding(4, 0)
		[
			SAssignNew(PhaseButtons.AddDefaulted_GetRef(), SButton).IsFocusable(false).ContentPadding(FMargin(0)).ButtonStyle(FCoreStyle::Get(), "NoBorder").OnClicked_Lambda([this, i]() { bTour = false; SetPhase(i); return FReply::Handled(); })
			[ SNew(SBorder).BorderImage(White).Padding(FMargin(14, 9)).BorderBackgroundColor_Lambda([this, i, Idle, Active]() { return FSlateColor(Phase == i ? Active : Idle); }) [ Label(FString::Printf(TEXT("%d  %s"), i + 1, *Setup->PhaseNames[i])) ] ]
		];
	}
	TSharedRef<SVerticalBox> Areas = SNew(SVerticalBox);
	for (int32 i = 0; i < Setup->AreaNames.Num(); ++i)
	{
		Areas->AddSlot().AutoHeight().Padding(0, 3)
		[
			SAssignNew(AreaButtons.AddDefaulted_GetRef(), SButton).IsFocusable(false).ContentPadding(FMargin(0)).ButtonStyle(FCoreStyle::Get(), "NoBorder").HAlign(HAlign_Fill).OnClicked_Lambda([this, i]() { bTour = false; SetArea(i); return FReply::Handled(); })
			[ SNew(SBorder).BorderImage(White).Padding(FMargin(14, 9)).BorderBackgroundColor_Lambda([this, i, Idle, Active]() { return FSlateColor(Area == i ? Active : Idle); }) [ Label(Setup->AreaNames[i]) ] ]
		];
	}
	TSharedRef<SOverlay> Root = SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(28)
		[
			SNew(SBorder).BorderImage(White).BorderBackgroundColor(Panel).Padding(FMargin(16, 10))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight() [ SNew(STextBlock).Font(Font(26, true)).ColorAndOpacity(FLinearColor::White).Text_Lambda([this]() { return FText::FromString(Setup->PhaseNames[Phase]); }) ]
				+ SVerticalBox::Slot().AutoHeight() [ SNew(STextBlock).Font(Font(14, true)).ColorAndOpacity(FLinearColor(1.f, .62f, .16f)).Text_Lambda([this]() { return FText::FromString(Setup->AreaNames[Area]); }) ]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(28)
		[ SNew(STextBlock).Font(Font(10, false)).ShadowOffset(FVector2D(1, 1)).ColorAndOpacity(FLinearColor(1, 1, 1, .85f)).Text_Lambda([this]() { static const TCHAR* N[4] = { TEXT("low"), TEXT("medium"), TEXT("high"), TEXT("best") }; return FText::FromString(FString::Printf(TEXT("Right-drag to orbit    Wheel to zoom    1-6 for phases    Left / Right to step    T plays the tour    H hides the menu    Q quality: %s    Esc quits"), N[FMath::Clamp(Quality, 0, 3)])); }) ]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(28)
		[
			SNew(SBorder).BorderImage(White).BorderBackgroundColor(Panel).Padding(FMargin(16, 10)).Visibility_Lambda([this]() { return Preparing() > 20 ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[ SNew(STextBlock).Font(Font(13, true)).ColorAndOpacity(FLinearColor::White).Text_Lambda([this]() { return FText::FromString(FString::Printf(TEXT("Preparing graphics for this PC. First run only, %d left."), Preparing())); }) ]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(28, 0)
		[ SNew(SBorder).BorderImage(White).BorderBackgroundColor(Panel).Padding(FMargin(10, 8)) [ Areas ] ]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 28)
		[ SNew(SBorder).BorderImage(White).BorderBackgroundColor(Panel).Padding(FMargin(6, 6)) [ Phases ] ];
	UI = Root;
	GEngine->GameViewport->AddViewportWidgetContent(Root, 10);
}

APortGameMode::APortGameMode()
{
	DefaultPawnClass = APortRig::StaticClass();
}
