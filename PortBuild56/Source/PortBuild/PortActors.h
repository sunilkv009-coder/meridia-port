#pragma once
#include "CoreMinimal.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/GameModeBase.h"
#include "PortActors.generated.h"

class UCameraComponent;
class UInstancedStaticMeshComponent;
class ALevelVariantSetsActor;

UENUM(BlueprintType)
enum class EPortMotion : uint8 { None, Route, Slew, Slide };

/** Moves cranes, vehicles and ships. Only works while the current phase shows the actor. */
UCLASS()
class PORTBUILD_API APortMover : public AStaticMeshActor
{
	GENERATED_BODY()
public:
	APortMover();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") EPortMotion Motion = EPortMotion::None;
	/** Seconds for one full loop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") float Period = 60.f;
	/** Where in the loop to start, 0 to 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") float Offset = 0.f;
	/** Slide distance in cm, or slew angle in degrees in Z. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") FVector Amplitude = FVector::ZeroVector;
	/** Places where this vehicle gives way to a train, in world cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") TArray<FBox> Crossings;
	/** Rail vehicles have right of way at crossings. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") bool bTrain = false;
	double Travelled = 0, Speed = 0; float Front = 0, Rear = 0;
	/** World points of the route. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") TArray<FVector> Points;
private:
	void Drive(double Dt); void Place(); FVector At(double Distance) const; double LimitAt(double Distance) const; FBox BoxAt(double Seconds) const;
	TArray<double> Cumulative, Limits, Entries;
	TArray<TWeakObjectPtr<APortMover>> Others, Trains;
	bool bClosed = false; double Cruise = 0;
	FVector BaseLocation;
	FRotator BaseRotation;
};

/** A group of containers drawn as instances of one detailed mesh. Paint and livery come from the per-instance random. */
UCLASS()
class PORTBUILD_API APortStack : public AActor
{
	GENERATED_BODY()
public:
	APortStack();
	UFUNCTION(BlueprintCallable, Category = "Port") void Fill(UStaticMesh* Mesh, const TArray<FTransform>& Boxes, int32 Seed);
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Port") TObjectPtr<UInstancedStaticMeshComponent> Stack;
};

USTRUCT(BlueprintType)
struct FPortView
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") FVector Target = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") FRotator Rotation = FRotator(-20, 0, 0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") float Distance = 100000.f;
	/** Direction the sunlight travels for this view. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") FRotator Sun = FRotator(-30, -40, 0);
};

/** All phase names, area names and camera views, editable in the level. Views are ordered phase by phase. */
UCLASS()
class PORTBUILD_API APortSetup : public AActor
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") TArray<FString> PhaseNames;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") TArray<FString> AreaNames;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Port") TArray<FPortView> Views;
};

/** Something the visitor can point at and click. */
struct FPortPlace
{
	TWeakObjectPtr<AStaticMeshActor> Actor;
	FString Name;
};

/** Orbit camera, phase switching, clickable buildings and the on-screen buttons. */
UCLASS()
class PORTBUILD_API APortRig : public APawn
{
	GENERATED_BODY()
public:
	APortRig();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

	UFUNCTION(BlueprintCallable, Category = "Port") void SetPhase(int32 Index);
	UFUNCTION(BlueprintCallable, Category = "Port") void SetArea(int32 Index);

	UPROPERTY(VisibleAnywhere, Category = "Port") TObjectPtr<UCameraComponent> Camera;
	int32 Phase = 0;
	int32 Area = 0;
private:
	void Key1() { SetPhase(0); } void Key2() { SetPhase(1); } void Key3() { SetPhase(2); }
	void Key4() { SetPhase(3); } void Key5() { SetPhase(4); } void Key6() { SetPhase(5); }
	void NextPhase() { SetPhase(Phase + 1); } void PrevPhase() { SetPhase(Phase - 1); }
	void ZoomIn(); void ZoomOut(); void ToggleUI();
	void BuildUI(); void ToggleTour(); void Quit(); void CycleQuality(); static int32 Preparing(); void SetQuality(int32 Level); void CycleUpscale(); void SetUpscale(int32 Level); void RunTraffic(float DeltaSeconds); void AutoQuality(float DeltaSeconds); void RunKeys(float DeltaSeconds);
	void RunShots(float DeltaSeconds);
	void FindPlaces(); void RefreshPlaces(); void UpdateHover(); void Highlight(int32 Place); void ClickPlace(); void FocusPlace(int32 Place);
	bool CursorPixel(FVector2D& Pixel, FVector2D& Local) const; void MoveCamera(float DeltaSeconds);

	UPROPERTY() TObjectPtr<APortSetup> Setup;
	UPROPERTY() TObjectPtr<ALevelVariantSetsActor> Variants;
	UPROPERTY() TObjectPtr<class ADirectionalLight> SunLight;
	UPROPERTY() TObjectPtr<class UMaterialInterface> Outline;
	TArray<FPortPlace> Places; int32 Hover = INDEX_NONE, Focus = INDEX_NONE; bool bFollow = false;
	FVector2D LabelAt = FVector2D::ZeroVector; TArray<float> PhaseGlow, AreaGlow;
	TSharedPtr<struct FSlateBrush> Round, RoundBig;
	// camera easing: short while a hand is on the mouse, long for flights between views
	FVector MoveSpeed = FVector::ZeroVector; double YawSpeed = 0, PitchSpeed = 0, ZoomSpeed = 0; float MoveEase = .55f, TurnEase = .55f, ZoomEase = .55f;
	TSharedPtr<class SWidget> UI;
	TArray<TSharedPtr<class SButton>> PhaseButtons, AreaButtons;
	// quality 0 low to 3 high; lowered by itself on slow machines, Q sets it by hand
	int32 Quality = 3; int32 Upscale = 0; bool bAuto = true; float AutoTime = -10.f; int32 AutoFrames = 0; double AutoLast = 0;
	bool bTour = false; float TourTime = 0.f;
	// -PortKeys: press every button and key through Slate, write the outcome, then quit
	bool bKeys = false; int32 KeyStep = -1; float KeyTime = 0.f; FString KeyLog; int32 KeyFails = 0; double WantPan = 0;
	bool bTraffic = false; TMap<FString, int32> Clashes; double TrafficTime = 0, WorstTurn = 0; int32 TrafficShot = 0; TMap<TWeakObjectPtr<APortMover>, double> LastYaw;
	FVector2D TestAt = FVector2D::ZeroVector; float TestDistance = 0.f;
	bool bPanning = false; TSharedPtr<class FPortDrag> Drag; FPortView Before;
	FPortView Goal, Now;
	// -PortShots: photograph every view, then quit
	bool bShots = false; int32 Shot = -1; float ShotTime = 0.f; FString ShotDir, Report; double FrameSum = 0; int32 FrameCount = 0;
	// Saved/shots.txt: optional close-ups, one per line: name phase x y z pitch yaw fov
	TArray<TArray<FString>> Extra; bool bFixed = false;
	double ShotSum = 0; int32 ShotFrames = 0;
};

UCLASS()
class PORTBUILD_API APortGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	APortGameMode();
};
