#include "NRPawn.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/GameViewportClient.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "NRHUD.h"
#include "NRSim.h"
#include "NRSynth.h"
#include "UnrealClient.h"

#include <initializer_list>

namespace NRPawnDetail
{
	constexpr double StepTime = 1.0 / 120.0;
	constexpr int32 PuffNum = 340;
	constexpr int32 SkidNum = 1200;
	constexpr int32 RainNum = 700;
	constexpr bool bUseMusic = false; // 配樂先拿掉，要放回來改成 true

	// 網頁座標（x, y 高度, z）轉成 Unreal（公分）
	FVector ToUE(double X, double Y, double Z)
	{
		return FVector(X * 100.0, Z * 100.0, Y * 100.0);
	}

	double ToYaw(double H)
	{
		return FMath::RadiansToDegrees(FMath::Atan2(FMath::Cos(H), FMath::Sin(H)));
	}

	FString Folder()
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("NA");
	}

	FString SaveFile()
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("NanyiRace.txt");
	}
}

using namespace NRPawnDetail;

// 把模擬裡的事件轉給 Pawn
struct FNRHost : public NRSim::IHost
{
	ANRPawn* Pawn = nullptr;

	virtual void Thud(double V) override { Pawn->OnThud(static_cast<float>(V)); }
	virtual void Hit(int Kind, double V) override { Pawn->OnHit(Kind, static_cast<float>(V)); }
	virtual void HitObs(int Type, double V) override { Pawn->OnHit(10 + Type, static_cast<float>(V)); }
	virtual void Drum(double V) override { Pawn->OnDrum(static_cast<float>(V)); }
	virtual void Boost(double V) override { Pawn->OnBoost(static_cast<float>(V)); }
	virtual void Beep(double Hz, double Seconds) override { Pawn->OnBeep(static_cast<float>(Hz), static_cast<float>(Seconds)); }
	virtual void Pop(NRSim::EPop Kind, double Amount) override { Pawn->OnPop(static_cast<int32>(Kind), static_cast<float>(Amount)); }
	virtual void Toast(NRSim::EToast Kind) override { Pawn->OnToast(static_cast<int32>(Kind)); }
	virtual void Landmark(int Index) override { Pawn->OnLandmark(Index); }
	virtual void Puff(double X, double Y, double Z, double Vx, double Vy, double Vz, double Size, double Life, double Alpha, double Spark) override
	{
		Pawn->AddPuff(FVector(X, Z, Y), FVector(Vx, Vz, Vy), static_cast<float>(Size), static_cast<float>(Life), static_cast<float>(Alpha), static_cast<float>(Spark));
	}
	virtual void ResetCamera() override { Pawn->OnCameraReset(); }
	virtual void Finished() override { Pawn->OnFinished(); }
};

ANRPawn::ANRPawn()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Root);
	Camera->bConstrainAspectRatio = false;
	Camera->bUsePawnControlRotation = false;
	Camera->bOverrideAspectRatioAxisConstraint = true;
	Camera->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV);
	Synth = CreateDefaultSubobject<UNRSynth>(TEXT("Synth"));
	Synth->SetupAttachment(Root);
	Synth->bAllowSpatialization = false;
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;
	SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (int32 Index = 0; Index < 4; ++Index)
	{
		CarUp[Index] = FVector::UpVector;
		bCarSnap[Index] = true;
	}
}

FLinearColor ANRPawn::CarColor(int32 Index)
{
	static const FColor Colors[4] = { FColor(0xb0, 0x12, 0x18), FColor(0x15, 0x53, 0xb8), FColor(0xe0, 0xa0, 0x10), FColor(0xd9, 0xdc, 0xdd) };
	return FLinearColor(Colors[FMath::Clamp(Index, 0, 3)]);
}

UStaticMesh* ANRPawn::FindMesh(const TCHAR* Path) const
{
	return LoadObject<UStaticMesh>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
}

UStaticMeshComponent* ANRPawn::AddMesh(UStaticMesh* Mesh, USceneComponent* Parent, bool bShadow)
{
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetupAttachment(Parent);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetGenerateOverlapEvents(false);
	Part->SetCastShadow(bShadow);
	if (Mesh)
	{
		Part->SetStaticMesh(Mesh);
	}
	Part->RegisterComponent();
	return Part;
}

UInstancedStaticMeshComponent* ANRPawn::AddInstanced(UStaticMesh* Mesh, bool bShadow, int32 CustomFloats)
{
	UInstancedStaticMeshComponent* Group = NewObject<UInstancedStaticMeshComponent>(this);
	Group->SetMobility(EComponentMobility::Movable);
	Group->SetupAttachment(Root);
	Group->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Group->SetGenerateOverlapEvents(false);
	Group->SetCastShadow(bShadow);
	Group->SetStaticMesh(Mesh);
	Group->RegisterComponent();
	if (CustomFloats > 0)
	{
		Group->SetNumCustomDataFloats(CustomFloats);
	}
	return Group;
}

void ANRPawn::BeginPlay()
{
	Super::BeginPlay();
	SetActorTransform(FTransform::Identity);

	const TCHAR* Command = FCommandLine::Get();
	bShots = FParse::Param(Command, TEXT("NRShots"));
	bPerf = FParse::Param(Command, TEXT("NRPerf"));
	bBot = bShots || bPerf || FParse::Param(Command, TEXT("NRBot"));
	bShowFps = FParse::Param(Command, TEXT("NRFps"));
#if PLATFORM_ANDROID || PLATFORM_IOS
	bTouch = true;
	bMobile = true;
	// 記憶體 4GB 以下的手機先用低配，玩家之後可以自己調高
	Quality = FPlatformMemory::GetPhysicalGBRam() <= 4 ? 0 : 1;
#else
	bTouch = FParse::Param(Command, TEXT("NRTouch"));
	bMobile = bTouch;
#endif

	LoadSave();
	if (bShots)
	{
		// 拍照比對要固定條件，不受玩家存檔影響
		Tod = 1;
		bRain = false;
		CamMode = 0;
	}
	FString DirText;
	if (FParse::Value(Command, TEXT("NRDir="), DirText))
	{
		bBackDir = DirText.Equals(TEXT("back"), ESearchCase::IgnoreCase);
	}
	FParse::Value(Command, TEXT("NRQ="), Quality);
	Quality = FMath::Clamp(Quality, 0, 3);
	if (FParse::Value(Command, TEXT("NRTod="), Tod))
	{
		Tod = FMath::Clamp(Tod, 0, 2);
		ShotPrefix = FString::Printf(TEXT("t%d_"), Tod);
	}
	if (FParse::Param(Command, TEXT("NRRain")))
	{
		bRain = true;
	}
	if (bBot)
	{
		bSolo = false;
		Diff = 1;
		CamMode = 0;
	}

	Host = new FNRHost();
	Host->Pawn = this;
	Sim = new NRSim::FSim();
	Sim->Host = Host;
	Sim->Load(bBackDir);

	BuildCars();
	BuildObstacles();
	BuildFx();
	ApplyQuality();
	ApplyLook();
	Synth->Start();
	SetScreen(ENRScreen::Menu);

	if (bShots)
	{
		const TCHAR* Names[] = { TEXT("start"), TEXT("dorm5"), TEXT("music"), TEXT("field"), TEXT("gx_up"), TEXT("gx_shed"), TEXT("gx_wall"), TEXT("gx_top"), TEXT("hall"), TEXT("workshop"), TEXT("avenue"), TEXT("han"), TEXT("lake"), TEXT("library"), TEXT("visual"), TEXT("gate"), TEXT("gallery") };
		const float Places[] = { 38.f, 95.f, 240.f, 520.f, 860.f, 940.f, 975.f, 1040.f, 1120.f, 1280.f, 1500.f, 1770.f, 1835.f, 1975.f, 2085.f, 2285.f, 2440.f };
		for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(Places)); ++Index)
		{
			FNRShot Shot;
			Shot.Name = FString::Printf(TEXT("%02d_%s"), Index, Names[Index]);
			Shot.S = bBackDir ? static_cast<float>(NRSim::FTrack::TN - 1) - Places[Index] : Places[Index];
			ShotList.Add(Shot);
		}
		ShotIndex = 0;
		ShotTimer = 0.f;
		SetScreen(ENRScreen::Race);
		PlaceForShot(ShotList[0]);
	}
	else if (bBot)
	{
		StartRace();
	}
}

void ANRPawn::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (Synth)
	{
		Synth->Stop();
	}
	delete Sim;
	Sim = nullptr;
	delete Host;
	Host = nullptr;
	Super::EndPlay(EndPlayReason);
}

// ---------- 存檔 ----------

void ANRPawn::LoadSave()
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *SaveFile()))
	{
		return;
	}
	TArray<FString> Lines;
	Text.ParseIntoArrayLines(Lines);
	for (const FString& Line : Lines)
	{
		FString Key;
		FString Value;
		if (!Line.Split(TEXT("="), &Key, &Value))
		{
			continue;
		}
		if (Key == TEXT("dir")) { bBackDir = FCString::Atoi(*Value) != 0; }
		else if (Key == TEXT("solo")) { bSolo = FCString::Atoi(*Value) != 0; }
		else if (Key == TEXT("diff")) { Diff = FMath::Clamp(FCString::Atoi(*Value), 0, 2); }
		else if (Key == TEXT("quality6")) { Quality = FMath::Clamp(FCString::Atoi(*Value), 0, 3); }
		else if (Key == TEXT("time")) { Tod = FMath::Clamp(FCString::Atoi(*Value), 0, 2); }
		else if (Key == TEXT("rain")) { bRain = FCString::Atoi(*Value) != 0; }
		else if (Key == TEXT("mute")) { bMute = FCString::Atoi(*Value) != 0; }
		else if (Key == TEXT("cam")) { CamMode = FMath::Clamp(FCString::Atoi(*Value), 0, 2); }
		else if (Key == TEXT("bestgo")) { BestGo = FCString::Atof(*Value); }
		else if (Key == TEXT("bestback")) { BestBack = FCString::Atof(*Value); }
	}
}

void ANRPawn::WriteSave()
{
	if (bBot)
	{
		return;
	}
	const FString Text = FString::Printf(TEXT("dir=%d\nsolo=%d\ndiff=%d\nquality6=%d\ntime=%d\nrain=%d\nmute=%d\ncam=%d\nbestgo=%.3f\nbestback=%.3f\n"),
		bBackDir ? 1 : 0, bSolo ? 1 : 0, Diff, Quality, Tod, bRain ? 1 : 0, bMute ? 1 : 0, CamMode, BestGo, BestBack);
	FFileHelper::SaveStringToFile(Text, *SaveFile());
}

// ---------- 建立車、障礙物、特效 ----------

void ANRPawn::BuildCars()
{
	WheelPos[0] = FVector(128.8, -100.9, 39.7);
	WheelPos[1] = FVector(128.6, 101.1, 39.7);
	WheelPos[2] = FVector(-160.3, -101.7, 39.7);
	WheelPos[3] = FVector(-160.3, 101.6, 39.7);

	UStaticMesh* Cube = FindMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Cylinder = FindMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Body = FindMesh(TEXT("/Game/Race/Car/SM_Car_Body.SM_Car_Body"));
	UStaticMesh* WheelF = FindMesh(TEXT("/Game/Race/Car/SM_Car_WheelF.SM_Car_WheelF"));
	UStaticMesh* WheelR = FindMesh(TEXT("/Game/Race/Car/SM_Car_WheelR.SM_Car_WheelR"));
	UStaticMesh* Flame = FindMesh(TEXT("/Game/Race/FX/SM_Flame.SM_Flame"));
	if (!Body)
	{
		Body = Cube;
		BodyScale = FVector(4.5, 1.9, 0.9);
		BodyOffset = FVector(0.0, 0.0, 65.0);
	}
	bRealWheel = WheelF != nullptr;
	if (!WheelR)
	{
		WheelR = WheelF;
	}
	if (!bRealWheel)
	{
		WheelF = Cylinder;
		WheelR = Cylinder;
		WheelMeshScale = FVector(0.79, 0.79, 0.24);
	}

	for (int32 Index = 0; Index < 4; ++Index)
	{
		USceneComponent* Base = NewObject<USceneComponent>(this);
		Base->SetMobility(EComponentMobility::Movable);
		Base->SetupAttachment(Root);
		Base->RegisterComponent();
		CarBase.Add(Base);

		UStaticMeshComponent* Shell = AddMesh(Body, Base, true);
		Shell->SetRelativeScale3D(BodyScale);
		CarBody.Add(Shell);

		UMaterialInstanceDynamic* Paint = nullptr;
		UMaterialInstanceDynamic* Brake = nullptr;
		const int32 PaintSlot = Shell->GetMaterialIndex(FName(TEXT("CarPaint")));
		if (PaintSlot != INDEX_NONE)
		{
			Paint = Shell->CreateDynamicMaterialInstance(PaintSlot);
			if (Paint)
			{
				Paint->SetVectorParameterValue(FName(TEXT("Color")), CarColor(Index));
			}
		}
		const int32 BrakeSlot = Shell->GetMaterialIndex(FName(TEXT("CarBrake")));
		if (BrakeSlot != INDEX_NONE)
		{
			Brake = Shell->CreateDynamicMaterialInstance(BrakeSlot);
		}
		CarPaint.Add(Paint);
		CarBrake.Add(Brake);

		for (int32 Wheel = 0; Wheel < 4; ++Wheel)
		{
			UStaticMeshComponent* Part = AddMesh(Wheel < 2 ? WheelF : WheelR, Base, true);
			Part->SetRelativeLocation(WheelPos[Wheel]);
			Part->SetRelativeScale3D(WheelMeshScale);
			CarWheel.Add(Part);
		}
		if (PaintSlot != INDEX_NONE)
		{
			AddCarKit(Shell, Cube, Cylinder, Index == 0);
		}
		for (int32 Side = 0; Side < 2; ++Side)
		{
			UStaticMeshComponent* Part = AddMesh(Flame, Base, false);
			Part->SetRelativeLocation(FVector(-220.0, Side == 0 ? -42.0 : 42.0, 36.0));
			Part->SetVisibility(false);
			CarFlame.Add(Part);
		}
	}

	BoostLight = NewObject<UPointLightComponent>(this);
	BoostLight->SetMobility(EComponentMobility::Movable);
	BoostLight->SetupAttachment(CarBase[0]);
	BoostLight->SetRelativeLocation(FVector(-290.0, 0.0, 55.0));
	BoostLight->SetCastShadows(false);
	BoostLight->SetIntensityUnits(ELightUnits::Candelas);
	BoostLight->SetLightColor(FLinearColor(0.25f, 0.5f, 1.f), false);
	BoostLight->SetAttenuationRadius(700.f);
	BoostLight->SetIntensity(0.f);
	BoostLight->RegisterComponent();
}

// 尾翼、擴散器、排氣管、車牌（跟網頁版同樣的位置）
void ANRPawn::AddCarKit(UStaticMeshComponent* Shell, UStaticMesh* Cube, UStaticMesh* Cylinder, bool bPlate)
{
	auto Skin = [Shell](const TCHAR* Slot) -> UMaterialInterface*
	{
		const int32 Found = Shell->GetMaterialIndex(FName(Slot));
		return Found != INDEX_NONE ? Shell->GetMaterial(Found) : nullptr;
	};
	UMaterialInterface* Carbon = Skin(TEXT("CarPaint2"));
	UMaterialInterface* Steel = Skin(TEXT("CarMetal"));
	auto Put = [this, Shell](UStaticMesh* Mesh, UMaterialInterface* Material, const FVector& At, const FVector& Size, const FRotator& Turn)
	{
		UStaticMeshComponent* Part = AddMesh(Mesh, Shell, true);
		Part->SetRelativeLocationAndRotation(At, Turn);
		Part->SetRelativeScale3D(Size / 100.0);
		if (Material)
		{
			Part->SetMaterial(0, Material);
		}
	};
	const FRotator Flat = FRotator::ZeroRotator;
	Put(Cube, Carbon, FVector(-193.0, 0.0, 118.0), FVector(34.0, 162.0, 3.2), FRotator(-6.0, 0.0, 0.0));
	Put(Cube, Carbon, FVector(-210.0, 0.0, 121.5), FVector(2.0, 162.0, 4.5), Flat);
	for (int32 Side = -1; Side <= 1; Side += 2)
	{
		Put(Cube, Carbon, FVector(-193.0, Side * 82.0, 115.0), FVector(46.0, 2.5, 20.0), Flat);
		Put(Cube, Carbon, FVector(-190.0, Side * 50.0, 104.0), FVector(16.0, 3.0, 27.0), Flat);
		Put(Cylinder, Steel, FVector(-217.0, Side * 42.0, 36.0), FVector(16.0, 16.0, 20.0), FRotator(90.0, 0.0, 0.0));
	}
	Put(Cube, Carbon, FVector(-208.0, 0.0, 20.0), FVector(42.0, 150.0, 4.0), Flat);
	for (int32 Fin = -2; Fin <= 2; ++Fin)
	{
		Put(Cube, Carbon, FVector(-210.0, Fin * 30.0, 26.0), FVector(40.0, 2.0, 17.0), Flat);
	}
	if (bPlate)
	{
		Put(Cube, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Race/Mat/M_R_LineW.M_R_LineW"), nullptr, LOAD_NoWarn | LOAD_Quiet), FVector(-226.5, 0.0, 52.0), FVector(1.5, 46.0, 16.0), Flat);
		UTextRenderComponent* Plate = NewObject<UTextRenderComponent>(this);
		Plate->SetMobility(EComponentMobility::Movable);
		Plate->SetupAttachment(Shell);
		Plate->SetRelativeLocationAndRotation(FVector(-227.8, 0.0, 52.0), FRotator(0.0, 180.0, 0.0));
		Plate->SetHorizontalAlignment(EHTA_Center);
		Plate->SetVerticalAlignment(EVRTA_TextCenter);
		Plate->SetWorldSize(11.f);
		Plate->SetTextRenderColor(FColor(18, 18, 18));
		Plate->SetText(FText::FromString(TEXT("NY-1225")));
		Plate->SetCastShadow(false);
		Plate->RegisterComponent();
	}
}

void ANRPawn::BuildObstacles()
{
	const TCHAR* Paths[5] = {
		TEXT("/Game/Race/Prop/SM_O_crate.SM_O_crate"), TEXT("/Game/Race/Prop/SM_O_cone.SM_O_cone"), TEXT("/Game/Race/Prop/SM_O_tyre.SM_O_tyre"),
		TEXT("/Game/Race/Prop/SM_O_bale.SM_O_bale"), TEXT("/Game/Race/Prop/SM_O_bar.SM_O_bar") };
	const FVector Backup[5] = { FVector(1.2), FVector(0.4, 0.4, 0.7), FVector(1.3, 1.3, 1.4), FVector(1.2, 1.2, 1.4), FVector(0.7, 0.7, 1.0) };
	UStaticMesh* Cube = FindMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	if (ObsMesh.Num() == 0)
	{
		for (int32 Kind = 0; Kind < 5; ++Kind)
		{
			UStaticMesh* Mesh = FindMesh(Paths[Kind]);
			ObsScale[Kind] = Mesh ? FVector::OneVector : Backup[Kind];
			ObsLift[Kind] = Mesh ? 0.0 : Backup[Kind].Z * 50.0;
			ObsMesh.Add(AddInstanced(Mesh ? Mesh : Cube, true, 0));
		}
	}
	for (UInstancedStaticMeshComponent* Group : ObsMesh)
	{
		Group->ClearInstances();
	}
	ObsSlot.Reset();
	TArray<FTransform> Start[5];
	for (NRSim::FObs& Ob : Sim->Ob)
	{
		ObsSlot.Add(Start[Ob.T].Num());
		Start[Ob.T].Add(FTransform(FQuat::Identity, ToUE(Ob.X, Ob.Y, Ob.Z), ObsScale[Ob.T]));
		Ob.bMoved = true;
	}
	for (int32 Kind = 0; Kind < 5; ++Kind)
	{
		if (Start[Kind].Num() > 0)
		{
			ObsMesh[Kind]->AddInstances(Start[Kind], false, true);
		}
	}

	for (UStaticMeshComponent* Part : LoosePart)
	{
		if (Part)
		{
			Part->DestroyComponent();
		}
	}
	LoosePart.Reset();
	for (UStaticMeshComponent* Part : DrumMesh)
	{
		if (Part)
		{
			Part->DestroyComponent();
		}
	}
	DrumMesh.Reset();

	// 跳台：單位尺寸 100 公分，原點在底部中心，所以往前移半個長度
	UStaticMesh* RampMesh = FindMesh(TEXT("/Game/Race/Prop/SM_O_ramp.SM_O_ramp"));
	for (const NRSim::FRampS& Ramp : Sim->Ramp)
	{
		const double Fx = FMath::Sin(Ramp.H);
		const double Fz = FMath::Cos(Ramp.H);
		const double Y0 = Sim->T.HAtS(Ramp.X, Ramp.Z, Ramp.S);
		const double Y1 = Sim->T.HAtS(Ramp.X + Fx * Ramp.L, Ramp.Z + Fz * Ramp.L, Ramp.S + 6);
		const FRotator Turn(FMath::RadiansToDegrees(FMath::Atan2(Y1 - Y0, Ramp.L)), ToYaw(Ramp.H), 0.0);
		UStaticMeshComponent* Part = AddMesh(RampMesh ? RampMesh : Cube, Root, true);
		if (RampMesh)
		{
			Part->SetWorldTransform(FTransform(Turn, ToUE(Ramp.X + Fx * Ramp.L * 0.5, (Y0 + Y1) * 0.5 + 0.02, Ramp.Z + Fz * Ramp.L * 0.5), FVector(Ramp.L, Ramp.W, Ramp.Hh)));
		}
		else
		{
			const FRotator Tilt(FMath::RadiansToDegrees(FMath::Atan2(Y1 - Y0 + Ramp.Hh, Ramp.L)), ToYaw(Ramp.H), 0.0);
			Part->SetWorldTransform(FTransform(Tilt, ToUE(Ramp.X + Fx * Ramp.L * 0.5, (Y0 + Y1 + Ramp.Hh) * 0.5, Ramp.Z + Fz * Ramp.L * 0.5), FVector(Ramp.L, Ramp.W, 0.08)));
		}
		LoosePart.Add(Part);
	}

	UStaticMesh* PadMesh = FindMesh(TEXT("/Game/Race/Prop/SM_O_pad.SM_O_pad"));
	for (const NRSim::FPadS& Pad : Sim->Pad)
	{
		const double Fx = FMath::Sin(Pad.H);
		const double Fz = FMath::Cos(Pad.H);
		const double Y0 = Sim->T.HAtS(Pad.X - Fx * 2.0, Pad.Z - Fz * 2.0, Pad.S);
		const double Y1 = Sim->T.HAtS(Pad.X + Fx * 2.0, Pad.Z + Fz * 2.0, Pad.S);
		const double L0 = Sim->T.HAtS(Pad.X + Fz * 1.8, Pad.Z - Fx * 1.8, Pad.S); // 左邊
		const double R0 = Sim->T.HAtS(Pad.X - Fz * 1.8, Pad.Z + Fx * 1.8, Pad.S); // 右邊
		const FRotator Turn(FMath::RadiansToDegrees(FMath::Atan2(Y1 - Y0, 4.0)), ToYaw(Pad.H), FMath::RadiansToDegrees(FMath::Atan2(L0 - R0, 3.6)));
		UStaticMeshComponent* Part = AddMesh(PadMesh ? PadMesh : Cube, Root, false);
		const double Mid = Sim->T.HAtS(Pad.X, Pad.Z, Pad.S);
		Part->SetWorldTransform(FTransform(Turn, ToUE(Pad.X, Mid + 0.04, Pad.Z), PadMesh ? FVector::OneVector : FVector(4.4, 3.8, 0.02)));
		LoosePart.Add(Part);
	}

	UStaticMesh* Drum = FindMesh(TEXT("/Game/Race/Prop/SM_O_drum.SM_O_drum"));
	UStaticMesh* Ball = FindMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	DrumScale = Drum ? 1.0 : 2.0; // 引擎內建的球半徑 50 公分
	for (int32 Index = 0; Index < static_cast<int32>(Sim->Mov.size()); ++Index)
	{
		UStaticMeshComponent* Part = AddMesh(Drum ? Drum : Ball, Root, true);
		DrumMesh.Add(Part);
	}
}

void ANRPawn::BuildFx()
{
	Puffs.SetNum(PuffNum);
	const FTransform Hidden(FQuat::Identity, FVector(0.0, 0.0, -100000.0), FVector(0.001));
	if (UStaticMesh* Mesh = FindMesh(TEXT("/Game/Race/FX/SM_Puff.SM_Puff")))
	{
		PuffTransforms.Init(Hidden, PuffNum);
		PuffMesh = AddInstanced(Mesh, false, 3);
		PuffMesh->AddInstances(PuffTransforms, false, true);
	}
	if (UStaticMesh* Mesh = FindMesh(TEXT("/Game/Race/FX/SM_Skid.SM_Skid")))
	{
		TArray<FTransform> Empty;
		Empty.Init(Hidden, SkidNum);
		SkidMesh = AddInstanced(Mesh, false, 1);
		SkidMesh->AddInstances(Empty, false, true);
	}
}

void ANRPawn::AddPuff(const FVector& Pos, const FVector& Vel, float Size, float Life, float Alpha, float Spark)
{
	if (Puffs.Num() == 0)
	{
		return;
	}
	NextPuff = (NextPuff + 1) % Puffs.Num();
	FNRPuff& Puff = Puffs[NextPuff];
	Puff.Pos = Pos;
	Puff.Vel = Vel;
	Puff.Size = Size;
	Puff.Life = Life;
	Puff.Total = Life;
	Puff.Alpha = Alpha;
	Puff.Spark = Spark;
	Puff.Spin = FMath::FRand() * 6.f;
}

void ANRPawn::AddSkid(FNRSkid& Skid, const FVector& Pos, float Alpha)
{
	if (Alpha > 0.f && Skid.bHas && SkidMesh)
	{
		const FVector Delta = Pos - Skid.Pos;
		const double Length = Delta.Size();
		if (Length > 5.0 && Length < 220.0)
		{
			NextSkid = (NextSkid + 1) % SkidNum;
			const FQuat Turn = FRotationMatrix::MakeFromXZ(Delta, FVector::UpVector).ToQuat();
			SkidMesh->UpdateInstanceTransform(NextSkid, FTransform(Turn, (Pos + Skid.Pos) * 0.5, FVector(Length / 100.0 * 1.03, 0.26, 1.0)), true, false, true);
			SkidMesh->SetCustomDataValue(NextSkid, 0, (Alpha + Skid.Alpha) * 0.5f, true);
		}
	}
	Skid.bHas = Alpha > 0.f;
	Skid.Pos = Pos;
	Skid.Alpha = Alpha;
}

// ---------- 模擬事件 ----------

void ANRPawn::OnPop(int32 Kind, float Amount)
{
	switch (Kind)
	{
	case NRSim::PopNitro: PopText = TEXT("氮氣"); break;
	case NRSim::PopMini: PopText = TEXT("出彎小噴"); break;
	case NRSim::PopStart: PopText = TEXT("完美起步"); break;
	case NRSim::PopPad: PopText = TEXT("加速帶"); break;
	default: PopText = FString::Printf(TEXT("騰空 %.1f 秒"), Amount); break;
	}
	PopLeft = 0.9f;
}

void ANRPawn::OnToast(int32 Kind)
{
	ToastText = TEXT("方向反了");
	ToastLeft = 1.8f;
}

void ANRPawn::OnLandmark(int32 Index)
{
	LandmarkText = FString(Sim->Lm(Index).N);
	LandmarkLeft = 2.6f;
}

void ANRPawn::OnFinished()
{
	const float Time = static_cast<float>(Sim->E[0].Done);
	float& Record = bBackDir ? BestBack : BestGo;
	bNewBest = Record <= 0.f || Time < Record;
	if (bNewBest)
	{
		Record = Time;
	}
	Best = Record;
	ResultWait = 4.2f;
	if (bMusic)
	{
		Synth->MusicHit();
		Music.State = NRMusic::FDirector::Done;
	}
	WriteSave();
}

void ANRPawn::OnThud(float Volume) { Synth->Thud(Volume); }
void ANRPawn::OnHit(int32 Kind, float Speed) { Synth->Hit(Kind, Speed); }
void ANRPawn::OnDrum(float Volume) { Synth->Drum(Volume); }
void ANRPawn::OnBoost(float Volume) { Synth->Boost(Volume); }
void ANRPawn::OnBeep(float Hz, float Seconds) { Synth->Beep(Hz, Seconds); }

// ---------- 配樂 ----------

void ANRPawn::ResetMusic()
{
	Synth->MusicStop();
	NRMusic::FCue Cue;
	bMusic = bUseMusic && Synth->LoadMusic(bBackDir, Cue);
	Music.Q = Cue;
	Music.Build(Sim->T.VT, NRSim::FTrack::START, NRSim::FTrack::FIN);
	Music.Reset(bBackDir ? BestBack : BestGo);
	MusicWait = 0;
}

void ANRPawn::TickMusic(double Dt)
{
	if (!bMusic || Sim->Phase != NRSim::PhRace)
	{
		return;
	}
	if (MusicWait > 0)
	{
		--MusicWait;
	}
	else if (Synth->MusicMoving.load())
	{
		Music.Sync(Synth->MusicPos.load(), Synth->MusicLooped.load());
	}
	const bool bWasJump = Music.bJump;
	if (Music.Tick(Sim->E[0].S, Sim->RaceT, Dt))
	{
		Synth->MusicStart();
		MusicWait = 12;
	}
	Synth->MusicRate.store(Music.Rate);
	if (Music.bJump && !bWasJump)
	{
		Synth->MusicJump(Music.JumpFrom, Music.JumpTo);
	}
}

// ---------- 選單 ----------

void ANRPawn::SetScreen(ENRScreen NewScreen)
{
	Screen = NewScreen;
	Selected = 0;
	RefreshRows();
	APlayerController* PC = GetPC();
	if (!PC)
	{
		return;
	}
	if (Screen == ENRScreen::Race)
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
	else
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PC->SetInputMode(Mode);
		PC->SetShowMouseCursor(true);
	}
}

void ANRPawn::RefreshRows()
{
	Rows.Reset();
	auto Add = [this](ENRItem Item, const TCHAR* Label, const TCHAR* Value)
	{
		FNRRow Row;
		Row.Item = Item;
		Row.Label = Label;
		Row.Value = Value;
		Rows.Add(Row);
	};
	const TCHAR* DiffNames[3] = { TEXT("輕鬆"), TEXT("普通"), TEXT("困難") };
	const TCHAR* TimeNames[3] = { TEXT("白天"), TEXT("傍晚"), TEXT("晚上") };
	const TCHAR* QualityNames[4] = { TEXT("低配"), TEXT("順暢"), TEXT("高"), TEXT("極致") };
	const TCHAR* SoundName = bMute ? TEXT("關") : TEXT("開");
	if (Screen == ENRScreen::Menu)
	{
		Add(ENRItem::Go, TEXT("出發"), TEXT(""));
		Add(ENRItem::Dir, TEXT("路線"), bBackDir ? TEXT("回程：湖邊出發") : TEXT("去程：五宿出發"));
		Add(ENRItem::Mode, TEXT("玩法"), bSolo ? TEXT("自己跑") : TEXT("跟對手比"));
		Add(ENRItem::Diff, TEXT("難度"), DiffNames[Diff]);
		Add(ENRItem::Time, TEXT("時段"), TimeNames[Tod]);
		Add(ENRItem::Rain, TEXT("天氣"), bRain ? TEXT("下雨") : TEXT("晴天"));
		Add(ENRItem::Quality, TEXT("畫質"), QualityNames[Quality]);
		Add(ENRItem::Sound, TEXT("聲音"), SoundName);
		Add(ENRItem::Quit, TEXT("離開遊戲"), TEXT(""));
	}
	else if (Screen == ENRScreen::Pause)
	{
		Add(ENRItem::Resume, TEXT("繼續"), TEXT(""));
		Add(ENRItem::Restart, TEXT("重新開始"), TEXT(""));
		Add(ENRItem::Quality, TEXT("畫質"), QualityNames[Quality]);
		Add(ENRItem::Sound, TEXT("聲音"), SoundName);
		Add(ENRItem::Home, TEXT("回主選單"), TEXT(""));
	}
	else if (Screen == ENRScreen::Result)
	{
		Add(ENRItem::Restart, TEXT("再跑一場"), TEXT(""));
		Add(ENRItem::Home, TEXT("回主選單"), TEXT(""));
	}
}

void ANRPawn::Activate(ENRItem Item, int32 Direction)
{
	const int32 Move = Direction == 0 ? 1 : Direction;
	switch (Item)
	{
	case ENRItem::Dir: LoadDirection(!bBackDir); break;
	case ENRItem::Mode: bSolo = !bSolo; break;
	case ENRItem::Diff: Diff = (Diff + Move + 3) % 3; break;
	case ENRItem::Quality: Quality = (Quality + Move + 4) % 4; ApplyQuality(); break;
	case ENRItem::Time: Tod = (Tod + Move + 3) % 3; ApplyLook(); break;
	case ENRItem::Rain: bRain = !bRain; ApplyLook(); break;
	case ENRItem::Sound: bMute = !bMute; break;
	default:
		if (Direction != 0)
		{
			return; // 按鈕不能左右切換
		}
		if (Item == ENRItem::Go || Item == ENRItem::Restart) { StartRace(); }
		else if (Item == ENRItem::Resume) { SetScreen(ENRScreen::Race); }
		else if (Item == ENRItem::Home) { GoHome(); }
		else if (Item == ENRItem::Quit) { QuitGame(); }
		return;
	}
	const int32 Keep = Selected;
	RefreshRows();
	Selected = FMath::Clamp(Keep, 0, FMath::Max(0, Rows.Num() - 1));
	WriteSave();
}

void ANRPawn::QuitGame()
{
	WriteSave();
	UKismetSystemLibrary::QuitGame(this, GetPC(), EQuitPreference::Quit, false);
}

void ANRPawn::LoadDirection(bool bBack)
{
	bBackDir = bBack;
	Sim->Load(bBack);
	BuildObstacles();
	for (bool& bSnap : bCarSnap)
	{
		bSnap = true;
	}
	MenuShot = -1;
}

void ANRPawn::StartRace()
{
	ResetMusic();
	Sim->StartRace(bSolo, Diff);
	Accum = 0.0;
	bCameraCut = true;
	bNewBest = false;
	PopLeft = ToastLeft = LandmarkLeft = 0.f;
	for (bool& bSnap : bCarSnap)
	{
		bSnap = true;
	}
	for (auto& Pair : Skids)
	{
		Pair[0].bHas = false;
		Pair[1].bHas = false;
	}
	SetScreen(ENRScreen::Race);
}

void ANRPawn::GoHome()
{
	Synth->MusicStop();
	bMusic = false;
	Sim->Home();
	for (bool& bSnap : bCarSnap)
	{
		bSnap = true;
	}
	MenuShot = -1;
	SetScreen(ENRScreen::Menu);
}

void ANRPawn::ApplyQuality()
{
	APlayerController* PC = GetPC();
	if (!PC)
	{
		return;
	}
	const int32 Level = FMath::Clamp(Quality, 0, 3);
	if (bMobile)
	{
		// 手機：沒有 Lumen 和 Nanite，主要靠解析度、陰影和後製來調
		const int32 Scale[4] = { 55, 70, 85, 100 };
		const TCHAR* Parts[] = { TEXT("ViewDistance"), TEXT("Shadow"), TEXT("PostProcess"), TEXT("Texture"), TEXT("Effects"), TEXT("Foliage"), TEXT("Shading") };
		for (const TCHAR* Part : Parts)
		{
			PC->ConsoleCommand(FString::Printf(TEXT("sg.%sQuality %d"), Part, Level), false);
		}
		PC->ConsoleCommand(FString::Printf(TEXT("r.ShadowQuality %d"), Level == 0 ? 0 : 2), false);
		PC->ConsoleCommand(FString::Printf(TEXT("r.BloomQuality %d"), Level == 0 ? 0 : 1), false);
		PC->ConsoleCommand(TEXT("r.MotionBlurQuality 0"), false);
		PC->ConsoleCommand(TEXT("t.MaxFPS 60"), false);
		ResPercent = Scale[Level];
		ResWait = 4.f;
		PC->ConsoleCommand(FString::Printf(TEXT("r.ScreenPercentage %d"), ResPercent), false);
		return;
	}
	const TCHAR* Groups[] = { TEXT("ViewDistance"), TEXT("AntiAliasing"), TEXT("Shadow"), TEXT("GlobalIllumination"), TEXT("Reflection"), TEXT("PostProcess"), TEXT("Texture"), TEXT("Effects"), TEXT("Foliage"), TEXT("Shading") };
	for (const TCHAR* Group : Groups)
	{
		PC->ConsoleCommand(FString::Printf(TEXT("sg.%sQuality %d"), Group, Level), false);
	}
	// 順暢用 Lumen Lite（全域光中級）加螢幕空間反射；低配才把即時全域光、逐像素陰影和雲都關掉
	const int32 Percents[4] = { 50, 67, 80, 100 };
	const bool bLumen = Level >= 2;
	const TCHAR* Names[] = { TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("r.Lumen.Reflections.Allow"), TEXT("r.VolumetricFog"), TEXT("r.Shadow.Virtual.Enable") };
	const int32 Values[] = { Level >= 1 ? 1 : 0, bLumen ? 1 : 0, bLumen ? 1 : 0, Level >= 1 ? 1 : 0 };
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(Names)); ++Index)
	{
		PC->ConsoleCommand(FString::Printf(TEXT("%s %d"), Names[Index], Values[Index]), false);
	}
	PC->ConsoleCommand(FString::Printf(TEXT("r.VolumetricCloud %d"), Quality >= 1 ? 1 : 0), false);
	// 這幾項寫在設定檔會蓋過畫質分級，選低也降不下來，所以改在這裡照等級給
	const TCHAR* TierNames[] = { TEXT("r.VolumetricCloud.ViewRaySampleMaxCount"), TEXT("r.Lumen.Reflections.DownsampleFactor"), TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), TEXT("r.Streaming.PoolSize") };
	const int32 TierValues[][4] = { { 64, 96, 160, 384 }, { 2, 2, 2, 1 }, { 1, 3, 4, 6 }, { 1000, 1800, 2600, 4000 } };
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(TierNames)); ++Index)
	{
		PC->ConsoleCommand(FString::Printf(TEXT("%s %d"), TierNames[Index], TierValues[Index][Level]), false);
	}
	// 掉幀時自動降解析度，穩在 60 格
	PC->ConsoleCommand(FString::Printf(TEXT("r.ScreenPercentage %d"), Percents[Level]), false);
	PC->ConsoleCommand(FString::Printf(TEXT("r.DynamicRes.MaxScreenPercentage %d"), Percents[Level]), false);
	PC->ConsoleCommand(FString::Printf(TEXT("r.DynamicRes.MinScreenPercentage %d"), FMath::Max(40, Percents[Level] - 22)), false);
	PC->ConsoleCommand(TEXT("r.DynamicRes.FrameTimeBudget 16.0"), false);
	PC->ConsoleCommand(FString::Printf(TEXT("r.DynamicRes.OperationMode %d"), bShots ? 0 : 2), false);
}

// ---------- 輸入 ----------

void ANRPawn::ApplyLook()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	struct FLook
	{
		double Pitch;
		double Yaw;
		float Lux;
		float Kelvin;
		float Sky;
		float Fog;
		float MinEV;
		float MaxEV;
	};
	// 晚上那盞「太陽」當月亮用
	const FLook Looks[3] = {
		{ -52.0, 62.0, 10.f, 6200.f, 1.5f, 0.006f, 0.8f, 4.5f },
		{ -17.0, 62.0, 8.5f, 4900.f, 1.7f, 0.009f, 0.0f, 4.0f },
		{ -42.0, 20.0, 0.20f, 9000.f, 2.0f, 0.008f, -2.2f, 1.6f },
	};
	// 手機的天空是照片，太陽方向和曝光要配合它
	const FLook Phone[3] = {
		{ -35.0, -38.9, 5.0f, 5800.f, 1.0f, 0.005f, 0.f, 0.f },
		{ -16.0, -28.8, 5.5f, 3900.f, 1.0f, 0.008f, 0.f, 0.f },
		{ -43.0, -51.3, 0.35f, 9000.f, 1.0f, 0.007f, 0.f, 0.f },
	};
	const FLook& Look = bMobile ? Phone[FMath::Clamp(Tod, 0, 2)] : Looks[FMath::Clamp(Tod, 0, 2)];
	const bool bNight = Tod == 2;
	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		if (ULightComponent* Light = It->GetLightComponent())
		{
			Light->SetWorldRotation(FRotator(Look.Pitch, Look.Yaw, 0.0));
			Light->SetIntensity(Look.Lux * (bRain ? 0.35f : 1.f));
			Light->SetTemperature(Look.Kelvin);
		}
	}
	for (TActorIterator<ASkyLight> It(World); It; ++It)
	{
		if (USkyLightComponent* Light = It->GetLightComponent())
		{
			Light->SetIntensity(Look.Sky);
		}
	}
	for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
	{
		if (UExponentialHeightFogComponent* Fog = It->GetComponent())
		{
			Fog->SetFogDensity(Look.Fog * (bRain ? 2.6f : 1.f));
		}
	}
	for (TActorIterator<APostProcessVolume> It(World); It; ++It)
	{
		It->Settings.bOverride_AutoExposureMinBrightness = true;
		It->Settings.bOverride_AutoExposureMaxBrightness = true;
		It->Settings.AutoExposureMinBrightness = Look.MinEV - (bRain ? 1.f : 0.f);
		It->Settings.AutoExposureMaxBrightness = Look.MaxEV;
		if (!bMobile)
		{
			// 像眼睛一樣慢慢適應，轉彎時畫面不會忽明忽暗
			It->Settings.bOverride_AutoExposureSpeedUp = true;
			It->Settings.bOverride_AutoExposureSpeedDown = true;
			It->Settings.AutoExposureSpeedUp = 1.2f;
			It->Settings.AutoExposureSpeedDown = 0.8f;
			// 陰影不能黑成一片：曝光補一點、暗部拉起來、對比放鬆
			const float Lift[3] = { 0.4f, 0.6f, 0.55f };
			It->Settings.bOverride_AutoExposureBias = true;
			It->Settings.AutoExposureBias = Lift[FMath::Clamp(Tod, 0, 2)];
			It->Settings.bOverride_FilmToe = true;
			It->Settings.FilmToe = 0.5f;
			It->Settings.bOverride_ColorContrast = true;
			It->Settings.ColorContrast = FVector4(1.06, 1.06, 1.06, 1.0);
			It->Settings.bOverride_VignetteIntensity = true;
			It->Settings.VignetteIntensity = 0.2f;
		}
		if (bMobile)
		{
			// 固定曝光：省下每格量亮度，也不會忽明忽暗
			const float Bias[3] = { 0.2f, 0.3f, 2.2f };
			It->Settings.bOverride_AutoExposureMethod = true;
			It->Settings.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
			It->Settings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
			It->Settings.AutoExposureApplyPhysicalCameraExposure = false;
			It->Settings.bOverride_AutoExposureBias = true;
			It->Settings.AutoExposureBias = Bias[FMath::Clamp(Tod, 0, 2)] + (bRain ? 0.5f : 0.f);
		}
	}

	// 有「Wet」的是路面、有「Lamp」的是路燈，只有第一次要找
	if (!bLookReady)
	{
		bLookReady = true;
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			UStaticMeshComponent* Part = It->GetStaticMeshComponent();
			if (!Part)
			{
				continue;
			}
			for (int32 Index = 0; Index < Part->GetNumMaterials(); ++Index)
			{
				UMaterialInterface* Material = Part->GetMaterial(Index);
				float Value = 0.f;
				if (!Material)
				{
					continue;
				}
				if (Material->GetScalarParameterValue(FHashedMaterialParameterInfo(FName(TEXT("SkyBright"))), Value))
				{
					SkyMat = Part->CreateAndSetMaterialInstanceDynamic(Index);
					continue;
				}
				if (Material->GetScalarParameterValue(FHashedMaterialParameterInfo(FName(TEXT("Wet"))), Value))
				{
					WetMats.Add(Part->CreateAndSetMaterialInstanceDynamic(Index));
				}
				else if (Material->GetScalarParameterValue(FHashedMaterialParameterInfo(FName(TEXT("Lamp"))), Value))
				{
					LampMats.Add(Part->CreateAndSetMaterialInstanceDynamic(Index));
				}
			}
		}
	}
	for (UMaterialInstanceDynamic* Material : WetMats)
	{
		if (Material)
		{
			Material->SetScalarParameterValue(TEXT("Wet"), bRain ? 1.f : 0.f);
		}
	}
	for (UMaterialInstanceDynamic* Material : LampMats)
	{
		if (Material)
		{
			Material->SetScalarParameterValue(TEXT("Lamp"), bNight ? 30.f : 0.f);
		}
	}

	if (SkyMat)
	{
		const TCHAR* Skies[3] = { TEXT("/Game/Race/Tex/T_Sky_day_BC.T_Sky_day_BC"), TEXT("/Game/Race/Tex/T_Sky_dusk_BC.T_Sky_dusk_BC"), TEXT("/Game/Race/Tex/T_Sky_night_BC.T_Sky_night_BC") };
		const float Bright[3] = { 1.3f, 1.0f, 0.10f };
		const int32 Pick = FMath::Clamp(Tod, 0, 2);
		if (UTexture2D* Sky = LoadObject<UTexture2D>(nullptr, Skies[Pick], nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			SkyMat->SetTextureParameterValue(TEXT("Sky"), Sky);
		}
		SkyMat->SetScalarParameterValue(TEXT("SkyBright"), Bright[Pick] * (bRain ? 0.7f : 1.f));
		SkyMat->SetScalarParameterValue(TEXT("SkyGrey"), bRain ? 0.8f : 0.f);
	}
	if (bMobile)
	{
		for (TActorIterator<ASkyLight> It(World); It; ++It)
		{
			if (USkyLightComponent* Light = It->GetLightComponent())
			{
				Light->RecaptureSky();
			}
		}
	}

	// 玩家車頭燈：晚上或下雨才開
	if (HeadLights.Num() == 0 && CarBase.Num() > 0)
	{
		for (int32 Side = -1; Side <= 1; Side += 2)
		{
			USpotLightComponent* Light = NewObject<USpotLightComponent>(this);
			Light->SetMobility(EComponentMobility::Movable);
			Light->SetupAttachment(CarBase[0]);
			Light->SetRelativeLocationAndRotation(FVector(205.0, Side * 68.0, 66.0), FRotator(-5.0, Side * 2.0, 0.0));
			Light->SetIntensityUnits(ELightUnits::Candelas);
			Light->SetLightColor(FLinearColor(1.f, 0.94f, 0.84f), false);
			Light->SetAttenuationRadius(6500.f);
			Light->SetInnerConeAngle(11.f);
			Light->SetOuterConeAngle(30.f);
			Light->SetCastShadows(!bMobile && Side > 0); // 一盞有影子就夠，省一半
			Light->RegisterComponent();
			HeadLights.Add(Light);
		}
	}
	for (USpotLightComponent* Light : HeadLights)
	{
		Light->SetIntensity(bNight ? 900.f : bRain ? 300.f : 0.f);
		Light->SetVisibility(bNight || bRain);
	}

	if (bRain && !RainMesh)
	{
		if (UStaticMesh* Mesh = FindMesh(TEXT("/Game/Race/FX/SM_Puff.SM_Puff")))
		{
			const int32 Drops = bMobile ? 220 : RainNum;
			RainPos.SetNum(Drops);
			for (FVector& Pos : RainPos)
			{
				Pos = FVector(FMath::FRandRange(-1800.0, 1800.0), FMath::FRandRange(-1800.0, 1800.0), FMath::FRandRange(-500.0, 1100.0));
			}
			RainTransforms.Init(FTransform(FQuat::Identity, FVector(0.0, 0.0, -100000.0), FVector(0.001)), Drops);
			RainMesh = AddInstanced(Mesh, false, 3);
			RainMesh->AddInstances(RainTransforms, false, true);
			for (int32 Index = 0; Index < Drops; ++Index)
			{
				RainMesh->SetCustomDataValue(Index, 0, 0.30f, false);
				RainMesh->SetCustomDataValue(Index, 1, 0.f, false);
				RainMesh->SetCustomDataValue(Index, 2, 0.f, Index == Drops - 1);
			}
		}
	}
	if (RainMesh)
	{
		RainMesh->SetVisibility(bRain);
	}
}

// 雨絲跟著鏡頭走，掉出範圍就從另一邊補回來
void ANRPawn::DrawRain(float DeltaSeconds)
{
	if (!bRain || !RainMesh || DeltaSeconds <= 0.f)
	{
		return;
	}
	const FVector Eye = Camera->GetComponentLocation();
	const FVector Fall(60.0, 0.0, -1900.0);
	const FVector Along = Fall.GetSafeNormal();
	auto Wrap = [](double Value, double Low, double High)
	{
		const double Span = High - Low;
		return Low + FMath::Fmod(FMath::Fmod(Value - Low, Span) + Span, Span);
	};
	for (int32 Index = 0; Index < RainPos.Num(); ++Index)
	{
		FVector& Pos = RainPos[Index];
		Pos += Fall * DeltaSeconds;
		const FVector Near(Wrap(Pos.X - Eye.X, -1800.0, 1800.0), Wrap(Pos.Y - Eye.Y, -1800.0, 1800.0), Wrap(Pos.Z - Eye.Z, -500.0, 1100.0));
		const FVector Place = Eye + Near;
		const FQuat Face = FRotationMatrix::MakeFromYZ(Along, -Near).ToQuat();
		const double Show = Near.SizeSquared() < 150.0 * 150.0 ? 0.001 : 1.0; // 太貼鏡頭的不畫
		RainTransforms[Index] = FTransform(Face, Place, FVector(0.014 * Show, 0.75 * Show, 1.0));
	}
	RainMesh->BatchUpdateInstancesTransforms(0, RainTransforms, true, true, true);
}

FNRPad ANRPawn::GetPad(int32 Index, float Width, float Height)
{
	const float U = FMath::Max(0.45f, Height / 1080.f);
	struct FPlace
	{
		float X; // 負的從右邊算
		float Y; // 負的從下面算
		float R;
		const TCHAR* Label;
	};
	static const FPlace Places[] = {
		{ 210.f, -200.f, 135.f, TEXT("左") }, { 510.f, -200.f, 135.f, TEXT("右") },
		{ -210.f, -210.f, 155.f, TEXT("甩尾") }, { -505.f, -185.f, 115.f, TEXT("氮氣") }, { -190.f, -500.f, 100.f, TEXT("煞車") },
		{ -700.f, 78.f, 56.f, TEXT("回") }, { -560.f, 78.f, 56.f, TEXT("鏡") }, { -420.f, 78.f, 56.f, TEXT("停") },
	};
	const FPlace& Place = Places[FMath::Clamp(Index, 0, static_cast<int32>(UE_ARRAY_COUNT(Places)) - 1)];
	FNRPad Pad;
	Pad.Center.X = Place.X < 0.f ? Width + Place.X * U : Place.X * U;
	Pad.Center.Y = Place.Y < 0.f ? Height + Place.Y * U : Place.Y * U;
	Pad.Radius = Place.R * U;
	Pad.Label = Place.Label;
	return Pad;
}

void ANRPawn::ReadTouch(APlayerController* PC)
{
	constexpr int32 PadNum = static_cast<int32>(ENRPad::Num);
	for (int32 Index = 0; Index < PadNum; ++Index)
	{
		bPadWas[Index] = bPadNow[Index];
		bPadNow[Index] = false;
	}
	TapAt = FVector2D(-1.0, -1.0);
	int32 Width = 0;
	int32 Height = 0;
	PC->GetViewportSize(Width, Height);
	if (Width <= 0 || Height <= 0)
	{
		return;
	}
	bool bAny = false;
	for (int32 Finger = 0; Finger < 10; ++Finger)
	{
		float X = 0.f;
		float Y = 0.f;
		bool bDown = false;
		PC->GetInputTouchState(static_cast<ETouchIndex::Type>(Finger), X, Y, bDown);
		if (!bDown)
		{
			continue;
		}
		bAny = true;
		if (!bTapWas)
		{
			TapAt = FVector2D(X, Y);
		}
		for (int32 Index = 0; Index < PadNum; ++Index)
		{
			const FNRPad Pad = GetPad(Index, static_cast<float>(Width), static_cast<float>(Height));
			if (FVector2D::Distance(Pad.Center, FVector2D(X, Y)) < Pad.Radius * 1.15)
			{
				bPadNow[Index] = true; // 範圍比畫出來的大一點，比較好按
				break;
			}
		}
	}
	bTapWas = bAny;
}

// 手機跑不到 45 格就自己把解析度往下調，一次一點，最低 40%
void ANRPawn::TuneResolution(float DeltaSeconds)
{
	if (!bMobile || Screen != ENRScreen::Race)
	{
		return;
	}
	ResWait -= DeltaSeconds;
	if (ResWait > 0.f)
	{
		return;
	}
	ResWait = 3.f;
	APlayerController* PC = GetPC();
	if (PC && Fps < 45.f && ResPercent > 40)
	{
		ResPercent = FMath::Max(40, ResPercent - 7);
		PC->ConsoleCommand(FString::Printf(TEXT("r.ScreenPercentage %d"), ResPercent), false);
	}
}

void ANRPawn::ReadInput()
{
	APlayerController* PC = GetPC();
	if (!PC)
	{
		return;
	}
	if (PC->WasInputKeyJustPressed(EKeys::F3))
	{
		bShowFps = !bShowFps;
	}
	if (bTouch)
	{
		ReadTouch(PC);
	}
	if (Screen == ENRScreen::Race)
	{
		RaceInput(PC);
	}
	else
	{
		MenuInput(PC);
	}
}

void ANRPawn::MenuInput(APlayerController* PC)
{
	if (Rows.Num() == 0)
	{
		return;
	}
	const float StickX = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
	const float StickY = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
	int32 Down = 0;
	int32 Right = 0;
	if (FMath::Abs(StickX) < 0.4f && FMath::Abs(StickY) < 0.4f)
	{
		bStickHeld = false;
	}
	else if (!bStickHeld && FMath::Max(FMath::Abs(StickX), FMath::Abs(StickY)) > 0.6f)
	{
		bStickHeld = true;
		if (FMath::Abs(StickY) > FMath::Abs(StickX)) { Down = StickY > 0.f ? -1 : 1; }
		else { Right = StickX > 0.f ? 1 : -1; }
	}
	if (PC->WasInputKeyJustPressed(EKeys::Down) || PC->WasInputKeyJustPressed(EKeys::S) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down)) { Down = 1; }
	if (PC->WasInputKeyJustPressed(EKeys::Up) || PC->WasInputKeyJustPressed(EKeys::W) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Up)) { Down = -1; }
	if (PC->WasInputKeyJustPressed(EKeys::Right) || PC->WasInputKeyJustPressed(EKeys::D) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right)) { Right = 1; }
	if (PC->WasInputKeyJustPressed(EKeys::Left) || PC->WasInputKeyJustPressed(EKeys::A) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left)) { Right = -1; }
	if (Down != 0)
	{
		Selected = (Selected + Down + Rows.Num()) % Rows.Num();
	}

	// 滑鼠：移動時選到哪一列，左鍵就按那一列
	bool bClick = false;
	float MouseX = 0.f;
	float MouseY = 0.f;
	const ANRHUD* Hud = Cast<ANRHUD>(PC->GetHUD());
	if (Hud && PC->GetMousePosition(MouseX, MouseY))
	{
		const int32 Hit = Hud->RowAt(MouseX, MouseY);
		const FVector2D Mouse(MouseX, MouseY);
		const bool bPressed = PC->WasInputKeyJustPressed(EKeys::LeftMouseButton);
		if (Hit != INDEX_NONE && Hit < Rows.Num() && (bPressed || !Mouse.Equals(LastMouse, 0.5)))
		{
			Selected = Hit;
			bClick = bPressed;
		}
		LastMouse = Mouse;
	}
	if (bTouch && Hud && TapAt.X >= 0.0)
	{
		const int32 Hit = Hud->RowAt(static_cast<float>(TapAt.X), static_cast<float>(TapAt.Y));
		if (Hit != INDEX_NONE && Hit < Rows.Num())
		{
			Selected = Hit;
			Activate(Rows[Hit].Item, 0);
			return;
		}
	}
	if (Right != 0)
	{
		Activate(Rows[Selected].Item, Right);
		return;
	}
	if (bClick || PC->WasInputKeyJustPressed(EKeys::Enter) || PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom))
	{
		Activate(Rows[Selected].Item, 0);
		return;
	}
	const bool bEscape = PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::Android_Back) || PC->WasInputKeyJustPressed(EKeys::P) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right);
	if (bEscape && Screen == ENRScreen::Pause)
	{
		SetScreen(ENRScreen::Race);
	}
	else if (bEscape && Screen == ENRScreen::Result)
	{
		GoHome();
	}
}

void ANRPawn::RaceInput(APlayerController* PC)
{
	NRSim::FInput& Key = Sim->Key;
	if (bBot)
	{
		if (PC->WasInputKeyJustPressed(EKeys::Escape))
		{
			QuitGame();
		}
		return;
	}
	auto Held = [PC](std::initializer_list<FKey> Keys)
	{
		for (const FKey& One : Keys)
		{
			if (PC->IsInputKeyDown(One)) { return true; }
		}
		return false;
	};
	auto Pressed = [PC](std::initializer_list<FKey> Keys)
	{
		for (const FKey& One : Keys)
		{
			if (PC->WasInputKeyJustPressed(One)) { return true; }
		}
		return false;
	};

	const float Stick = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
	const float Gas = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis);
	const float Brake = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
	const float Axis = FMath::Abs(Stick) > 0.12f ? Stick : (Held({ EKeys::Gamepad_DPad_Right }) ? 1.f : 0.f) - (Held({ EKeys::Gamepad_DPad_Left }) ? 1.f : 0.f);
	Key.L = FMath::Max(Held({ EKeys::Left, EKeys::A }) ? 1.0 : 0.0, static_cast<double>(FMath::Max(0.f, -Axis)));
	Key.R = FMath::Max(Held({ EKeys::Right, EKeys::D }) ? 1.0 : 0.0, static_cast<double>(FMath::Max(0.f, Axis)));
	Key.bUp = Held({ EKeys::Up, EKeys::W }) || Gas > 0.1f;
	Key.bDn = Held({ EKeys::Down, EKeys::S }) || Brake > 0.15f;
	Key.bDr = Held({ EKeys::LeftShift, EKeys::RightShift, EKeys::J, EKeys::Gamepad_RightShoulder, EKeys::Gamepad_FaceButton_Right });

	auto PadHeld = [this](ENRPad Pad) { return bPadNow[static_cast<int32>(Pad)]; };
	auto PadTap = [this](ENRPad Pad) { return bPadNow[static_cast<int32>(Pad)] && !bPadWas[static_cast<int32>(Pad)]; };
	if (bTouch)
	{
		// 觸控自動加油門，只要管方向、甩尾、氮氣、煞車
		Key.L = FMath::Max(Key.L, PadHeld(ENRPad::Left) ? 1.0 : 0.0);
		Key.R = FMath::Max(Key.R, PadHeld(ENRPad::Right) ? 1.0 : 0.0);
		Key.bDn = Key.bDn || PadHeld(ENRPad::Brake);
		Key.bUp = Key.bUp || !Key.bDn;
		Key.bDr = Key.bDr || PadHeld(ENRPad::Drift);
		if (PadTap(ENRPad::Drift) && Sim->E[0].Win > 0.0 && Key.L + Key.R < 0.5)
		{
			Sim->GasTap(); // 甩完放手再點一下甩尾，就是小噴
		}
		if (PadTap(ENRPad::Nitro))
		{
			if (Sim->Phase == NRSim::PhCount) { Sim->GasTap(); }
			else { Sim->UseN(); }
		}
		if (PadTap(ENRPad::Reset)) { Sim->Reset(); }
		if (PadTap(ENRPad::View)) { NextCamera(); }
	}
	const bool bPadGas = Gas > 0.5f && PadUp <= 0.5f;
	PadUp = Gas;
	if (bPadGas || Pressed({ EKeys::Up, EKeys::W }))
	{
		Sim->GasTap();
	}
	if (Pressed({ EKeys::SpaceBar, EKeys::K, EKeys::Gamepad_FaceButton_Bottom }))
	{
		Sim->UseN();
	}
	if (Pressed({ EKeys::R, EKeys::Gamepad_FaceButton_Left }))
	{
		Sim->Reset();
	}
	if (Pressed({ EKeys::C, EKeys::Gamepad_FaceButton_Top }))
	{
		NextCamera();
	}
	if ((Pressed({ EKeys::Escape, EKeys::P, EKeys::Gamepad_Special_Right, EKeys::Android_Back }) || (bTouch && PadTap(ENRPad::Pause))) && (Sim->Phase == NRSim::PhRace || Sim->Phase == NRSim::PhCount))
	{
		Key = NRSim::FInput();
		SetScreen(ENRScreen::Pause);
	}
}

void ANRPawn::NextCamera()
{
	const TCHAR* Names[3] = { TEXT("近距離"), TEXT("遠距離"), TEXT("車內") };
	CamMode = (CamMode + 1) % 3;
	bCameraCut = true;
	ToastText = Names[CamMode];
	ToastLeft = 1.2f;
	WriteSave();
}

// ---------- 每一格 ----------

void ANRPawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Sim)
	{
		return;
	}
	const float Delta = FMath::Min(DeltaSeconds, 0.1f);
	Fps = FMath::Lerp(Fps, DeltaSeconds > 0.f ? 1.f / DeltaSeconds : 0.f, 0.05f);
	Clock += Delta;
	ReadInput();

	const bool bHold = bShots && !bShotAction; // 定點拍照時不跑模擬
	const bool bRun = !bHold && (Screen == ENRScreen::Race || Screen == ENRScreen::Result);
	if (bRun)
	{
		Accum = FMath::Min(Accum + Delta, 0.1);
		while (Accum >= StepTime)
		{
			if (bBot)
			{
				Sim->BotKeys();
				if (Sim->E[0].N >= 1.0 && Sim->E[0].Dr == 0 && Sim->E[0].V() > 30.0)
				{
					Sim->UseN();
				}
			}
			Sim->Step(StepTime);
			Accum -= StepTime;
		}
		if (Screen == ENRScreen::Race)
		{
			TickMusic(Delta);
		}
		if (Sim->Phase == NRSim::PhDone && Screen == ENRScreen::Race)
		{
			ResultWait -= Delta;
			if (ResultWait <= 0.f)
			{
				SetScreen(ENRScreen::Result);
			}
		}
	}
	const float Moving = Screen == ENRScreen::Pause ? 0.f : Delta;
	PopLeft = FMath::Max(0.f, PopLeft - Moving);
	ToastLeft = FMath::Max(0.f, ToastLeft - Moving);
	LandmarkLeft = FMath::Max(0.f, LandmarkLeft - Moving);

	// 模擬固定每秒 120 次，畫面照剩下的時間往前推一點點，高更新率螢幕才不會抖
	NRSim::FCar View[4];
	const double Ahead = bRun && Sim->Phase >= NRSim::PhRace ? Accum : 0.0;
	for (int32 Index = 0; Index < 4; ++Index)
	{
		NRSim::FCar& Car = View[Index];
		Car = Sim->E[Index];
		Car.X += Car.Vx * Ahead;
		Car.Z += Car.Vz * Ahead;
		Car.H += Car.W * Ahead;
		Car.Y = Car.bAir ? Car.Y + Car.Vy * Ahead : Sim->GAt(Car.X, Car.Z, Car.Seg);
		DrawCar(Car, Index, Screen == ENRScreen::Pause || bHold ? 0.f : FMath::Max(Delta, 0.001f));
	}
	DrawObstacles(Moving);
	DrawCamera(View[0], Moving);
	DrawFx(Moving);
	DrawRain(Moving);
	TuneResolution(Delta);
	DrawSound(View[0]);

	if (bShots)
	{
		TickShots(DeltaSeconds);
	}
	if (bPerf)
	{
		TickPerf();
	}
}

void ANRPawn::DrawCar(const NRSim::FCar& Car, int32 Index, float DeltaSeconds)
{
	USceneComponent* Base = CarBase[Index];
	if (Index > 0 && Base->IsVisible() != Car.bOn) // 自己的車由鏡頭決定要不要藏
	{
		Base->SetVisibility(Car.bOn, true);
	}
	if (!Car.bOn)
	{
		return;
	}
	const double Dt = DeltaSeconds;
	const double S = FMath::Sin(Car.H);
	const double K = FMath::Cos(Car.H);
	const double L = 1.35;
	const double W = 0.82;
	const double V = Car.V();
	const double Front = Car.bAir ? Car.Y + FMath::Clamp(Car.Vy / FMath::Max(V, 10.0), -0.22, 0.3) * L : Sim->GAt(Car.X + S * L, Car.Z + K * L, Car.Seg);
	const double Rear = Car.bAir ? Car.Y * 2.0 - Front : Sim->GAt(Car.X - S * L, Car.Z - K * L, Car.Seg);
	const double RightY = Sim->T.HAtS(Car.X - K * W, Car.Z + S * W, Car.Seg);
	const double LeftY = Sim->T.HAtS(Car.X + K * W, Car.Z - S * W, Car.Seg);
	const FVector Forward = FVector(S * 2.0 * L, K * 2.0 * L, Front - Rear).GetSafeNormal();
	const FVector Side = FVector(-K * 2.0 * W, S * 2.0 * W, RightY - LeftY).GetSafeNormal();
	const FVector Up = FVector::CrossProduct(Forward, Side).GetSafeNormal();
	if (bCarSnap[Index])
	{
		bCarSnap[Index] = false;
		CarUp[Index] = Up;
		CarRoll[Index] = CarPitch[Index] = 0.0;
	}
	CarUp[Index] = FMath::Lerp(CarUp[Index], Up, 1.0 - FMath::Exp(-Dt * (Car.bAir ? 3.0 : 12.0))).GetSafeNormal();
	const FQuat Turn = FRotationMatrix::MakeFromZX(CarUp[Index], Forward).ToQuat();
	Base->SetWorldLocationAndRotation(ToUE(Car.X, (Front + Rear) * 0.5, Car.Z), Turn);

	const double Slip = -Car.Be;
	CarRoll[Index] = FMath::Lerp(CarRoll[Index], FMath::Clamp(Car.W * V * 0.0021 - (Car.Dr ? Slip * 0.035 : 0.0), -0.075, 0.075), FMath::Min(1.0, Dt * 7.0));
	CarPitch[Index] = FMath::Lerp(CarPitch[Index], FMath::Clamp(-Car.Acc * 0.0022 - (Car.Nt > 0.0 ? 0.022 : 0.0), -0.05, 0.04), FMath::Min(1.0, Dt * 6.0));
	const double Shiver = FMath::Sin(Clock * 41.0 + Index) * 0.25 * FMath::Min(1.0, V / 20.0);
	CarBody[Index]->SetRelativeLocationAndRotation(BodyOffset + FVector(0.0, 0.0, Shiver), FRotator(-FMath::RadiansToDegrees(CarPitch[Index]), 0.0, FMath::RadiansToDegrees(CarRoll[Index])));

	CarSpin[Index] = FMath::Fmod(CarSpin[Index] + V * Dt / WheelRadius, 2.0 * UE_DOUBLE_PI);
	const double SteerYaw = -FMath::RadiansToDegrees(FMath::Clamp(-Car.St * 0.42 - Car.Be * 0.8, -0.62, 0.62));
	const FQuat Roll = FRotator(-FMath::RadiansToDegrees(CarSpin[Index]), 0.0, 0.0).Quaternion();
	for (int32 Wheel = 0; Wheel < 4; ++Wheel)
	{
		const FQuat Steer = Wheel < 2 ? FRotator(0.0, SteerYaw, 0.0).Quaternion() : FQuat::Identity;
		// 輪子模型只有右側朝外的版本，左側轉半圈；內建圓柱是直的，要先躺下來
		const FQuat Flip = !bRealWheel ? FRotator(0.0, 0.0, 90.0).Quaternion() : Wheel % 2 == 0 ? FRotator(0.0, 180.0, 0.0).Quaternion() : FQuat::Identity;
		CarWheel[Index * 4 + Wheel]->SetRelativeRotation(Steer * Roll * Flip);
	}

	if (CarBrake[Index])
	{
		CarBrake[Index]->SetScalarParameterValue(FName(TEXT("Glow")), Car.Brk ? 1.f : 0.f);
	}
	const double Bo = Car.Nt > 0.0 ? 1.0 : Car.Mini > 0.0 ? 0.6 : 0.0;
	for (int32 Pipe = 0; Pipe < 2; ++Pipe)
	{
		UStaticMeshComponent* Flame = CarFlame[Index * 2 + Pipe];
		Flame->SetVisibility(Bo > 0.0);
		if (Bo > 0.0)
		{
			const double Long = Bo * (Car.Nt > 0.0 ? 1.15 : 0.8) * (0.85 + 0.2 * FMath::Sin(Clock * 47.0 + Pipe));
			Flame->SetRelativeScale3D(FVector(Long, 1.0 + 0.12 * FMath::Sin(Clock * 60.0), 1.0 + 0.12 * FMath::Sin(Clock * 60.0)));
		}
	}
	if (Index == 0)
	{
		BoostLight->SetIntensity(static_cast<float>(Bo * (55.0 + FMath::FRand() * 25.0)));
	}
	if (DeltaSeconds <= 0.f)
	{
		return;
	}

	// 胎痕和煙
	const double Hot = Car.bAir ? 0.0 : Car.Dr && V > 11.0 ? FMath::Min(1.0, FMath::Abs(Car.Be) * 1.7) : Car.Brk && V > 14.0 ? 0.4 : 0.0;
	for (int32 Pair = 0; Pair < 2; ++Pair)
	{
		const double Sd = Pair == 0 ? -1.0 : 1.0;
		const double Wx = Car.X - S * 1.5 - K * 0.95 * Sd;
		const double Wz = Car.Z - K * 1.5 + S * 0.95 * Sd;
		FNRSkid& Skid = Skids[Index][Pair];
		Skid.Travel += static_cast<float>(V * Dt);
		if (Skid.Travel > 0.55f || Hot <= 0.0)
		{
			Skid.Travel = 0.f;
			AddSkid(Skid, ToUE(Wx, Hot > 0.0 ? Sim->T.HAtS(Wx, Wz, Car.Seg) + 0.035 : 0.0, Wz), static_cast<float>(Hot * 0.62));
		}
		if (Hot > 0.25 && FMath::FRand() < DeltaSeconds * (Index == 0 ? 60.f : 24.f))
		{
			AddPuff(FVector(Wx, Wz, Car.Y + 0.18), FVector(Car.Vx * 0.16 + (FMath::FRand() - 0.5) * 1.4, Car.Vz * 0.16 + (FMath::FRand() - 0.5) * 1.4, 0.5 + FMath::FRand() * 0.7), 0.7f, 0.9f + FMath::FRand() * 0.6f, static_cast<float>(0.55 * Hot), 0.f);
		}
	}
	// 濕路面的水霧
	if (V > 18.0 && !Car.bAir && FMath::FRand() < DeltaSeconds * V * 0.5)
	{
		AddPuff(FVector(Car.X - S * 2.1 + (FMath::FRand() - 0.5) * 1.5, Car.Z - K * 2.1 + (FMath::FRand() - 0.5) * 1.5, Car.Y + 0.15), FVector(Car.Vx * 0.4, Car.Vz * 0.4, 0.7), 0.5f, 0.45f, 0.10f, 0.f);
	}
}

void ANRPawn::DrawObstacles(float DeltaSeconds)
{
	bool bDirty[5] = {};
	for (int32 Index = 0; Index < static_cast<int32>(Sim->Ob.size()); ++Index)
	{
		NRSim::FObs& Ob = Sim->Ob[Index];
		if (!Ob.bMoved)
		{
			continue;
		}
		Ob.bMoved = false;
		const double Tilt = Ob.A != 0.0 ? Ob.A : Ob.Wob > 0.0 ? FMath::Sin(Clock * 40.0) * 0.12 * Ob.Wob : 0.0;
		const FRotator Turn(FMath::RadiansToDegrees(Tilt), ToYaw(Ob.H + Ob.B), FMath::RadiansToDegrees(Ob.C));
		const FVector Scale = Ob.St == 2 ? FVector(0.001) : ObsScale[Ob.T];
		ObsMesh[Ob.T]->UpdateInstanceTransform(ObsSlot[Index], FTransform(Turn, ToUE(Ob.X, Ob.Y, Ob.Z) + FVector(0.0, 0.0, ObsLift[Ob.T]), Scale), true, false, false);
		bDirty[Ob.T] = true;
	}
	for (int32 Kind = 0; Kind < 5; ++Kind)
	{
		if (bDirty[Kind])
		{
			ObsMesh[Kind]->MarkRenderStateDirty();
		}
	}
	for (int32 Index = 0; Index < DrumMesh.Num(); ++Index)
	{
		const NRSim::FMovS& Mov = Sim->Mov[Index];
		// 往右滾：軸向是車道方向，所以模型的 Y 軸要對到前進方向
		const FQuat Lie = FRotator(0.0, ToYaw(Mov.H) - 90.0, 0.0).Quaternion();
		const FQuat Spin = FRotator(FMath::RadiansToDegrees(Mov.O / Mov.R), 0.0, 0.0).Quaternion();
		DrumMesh[Index]->SetWorldTransform(FTransform(Lie * Spin, ToUE(Mov.X, Mov.Y + Mov.R, Mov.Z), FVector(Mov.R * DrumScale)));
	}
}

void ANRPawn::DrawFx(float DeltaSeconds)
{
	const FVector Eye = Camera->GetComponentLocation();
	for (int32 Index = 0; Index < Puffs.Num(); ++Index)
	{
		FNRPuff& Puff = Puffs[Index];
		if (Puff.Life > 0.f && DeltaSeconds > 0.f)
		{
			Puff.Life -= DeltaSeconds;
			Puff.Pos += Puff.Vel * DeltaSeconds;
			if (Puff.Spark > 0.f)
			{
				Puff.Vel.Z -= (Puff.Spark > 1.f ? 5.0 : 9.0) * DeltaSeconds;
				if (Puff.Spark > 1.f)
				{
					Puff.Vel.X *= 1.0 - DeltaSeconds * 1.1;
					Puff.Vel.Y *= 1.0 - DeltaSeconds * 1.1;
				}
			}
			else
			{
				Puff.Vel.X *= 1.0 - DeltaSeconds * 1.5;
				Puff.Vel.Y *= 1.0 - DeltaSeconds * 1.5;
				Puff.Size += DeltaSeconds * 2.6f;
				Puff.Spin += DeltaSeconds * 0.5f;
			}
		}
		if (!PuffMesh)
		{
			continue;
		}
		const float T = FMath::Max(0.f, Puff.Life / Puff.Total);
		if (T <= 0.f)
		{
			PuffTransforms[Index] = FTransform(FQuat::Identity, FVector(0.0, 0.0, -100000.0), FVector(0.001));
			continue;
		}
		const FVector Place = Puff.Pos * 100.0;
		// 平面朝上（+Z）的模型，轉成面向鏡頭
		const FQuat Face = FRotationMatrix::MakeFromZX(Eye - Place, FVector::UpVector).ToQuat() * FRotator(0.0, FMath::RadiansToDegrees(Puff.Spin), 0.0).Quaternion();
		PuffTransforms[Index] = FTransform(Face, Place, FVector(FMath::Max(0.01f, Puff.Size)));
		const float Alpha = Puff.Spark > 0.f ? T : Puff.Alpha * T * FMath::Min(1.f, (1.f - T) * 8.f);
		PuffMesh->SetCustomDataValue(Index, 0, Alpha, false);
		PuffMesh->SetCustomDataValue(Index, 1, Puff.Spark > 1.f ? 7.f : Puff.Spark > 0.f ? 5.f : 0.f, false);
		PuffMesh->SetCustomDataValue(Index, 2, Puff.Spark > 1.f ? FMath::Frac(Puff.Spark) : 0.07f, false);
	}
	if (PuffMesh)
	{
		PuffMesh->BatchUpdateInstancesTransforms(0, PuffTransforms, true, true, true);
	}
}

APlayerController* ANRPawn::GetPC() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetFirstPlayerController() : nullptr;
}

float ANRPawn::GetAspect() const
{
	FVector2D Size(16.0, 9.0);
	if (GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->GetViewportSize(Size);
	}
	return Size.Y > 1.0 ? static_cast<float>(Size.X / Size.Y) : 16.f / 9.f;
}

void ANRPawn::DrawCamera(const NRSim::FCar& Car, float DeltaSeconds)
{
	const double Dt = DeltaSeconds;
	const double Aspect = GetAspect();
	// 網頁的視角是垂直的，Unreal 是水平的
	auto Wide = [Aspect](double Vertical)
	{
		return static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(Vertical) * 0.5) * Aspect)));
	};
	APlayerController* PC = GetPC();
	auto Cut = [PC]()
	{
		if (PC && PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->SetGameCameraCutThisFrame();
		}
	};
	FPostProcessSettings& Post = Camera->PostProcessSettings;
	Post.bOverride_MotionBlurAmount = true;
	Post.bOverride_MotionBlurMax = true;
	Post.bOverride_SceneFringeIntensity = true;

	const double TN = NRSim::FTrack::TN;
	if (Screen == ENRScreen::Menu || Screen == ENRScreen::Result)
	{
		const double Shots[6][6] = { { 16.0, 2.6, 1.1, 14, 40, 0 }, { TN * .39, 1.5, 2.2, 26, 60, 0 }, { TN * .55, -4, 2.6, 22, 60, 0 }, { TN * .43, -1, 3.4, 30, 70, 0 }, { TN * .74, -4, 1.7, 16, 60, 2 }, { TN * .1, 3, 2, 24, 60, 0 } };
		const int32 Which = static_cast<int32>(Clock / 9.0) % 6;
		const double* Shot = Shots[Which];
		const double U = FMath::Fmod(Clock, 9.0) / 9.0;
		const NRSim::FPos A = Sim->T.At(Shot[0] + U * Shot[3], Shot[1]);
		const NRSim::FPos B = Sim->T.At(Shot[0] + Shot[4], Shot[5]);
		const FVector Eye = ToUE(A.X, Sim->T.HAtS(A.X, A.Z, NRSim::Rnd(Shot[0] + U * Shot[3])) + Shot[2], A.Z);
		const FVector Aim = ToUE(B.X, Sim->T.HAtS(B.X, B.Z, NRSim::Rnd(Shot[0] + Shot[4])) + 1.4, B.Z);
		Camera->SetWorldLocationAndRotation(Eye, (Aim - Eye).Rotation());
		Camera->SetFieldOfView(Wide(46.0));
		Post.MotionBlurAmount = 0.f;
		Post.SceneFringeIntensity = 0.f;
		if (Which != MenuShot)
		{
			MenuShot = Which;
			Cut();
		}
		bCameraCut = true;
		if (!CarBody[0]->IsVisible())
		{
			CarBase[0]->SetVisibility(true, true);
		}
		return;
	}

	const double V = Car.V();
	const double Bo = Car.Nt > 0.0 ? 1.0 : Car.Mini > 0.0 ? 0.5 : 0.0;
	const double Dv = V > 3.0 ? FMath::Atan2(Car.Vx, Car.Vz) : Car.H;
	const double Want = Car.H + NRSim::AngD(Dv - Car.H) * (Car.Dr ? 0.58 : 0.3);
	const bool bCut = bCameraCut;
	if (bCut)
	{
		CamYaw = Car.H;
		CamFov = 60.0;
		CamRoll = 0.0;
		Cut();
	}
	CamYaw += NRSim::AngD(Want - CamYaw) * (1.0 - FMath::Exp(-Dt * (Car.Dr ? 5.2 : 8.0)));
	CamFov += (60.0 + V * 0.22 + Bo * 11.0 - CamFov) * FMath::Min(1.0, Dt * 5.0);
	const double S = FMath::Sin(CamYaw);
	const double K = FMath::Cos(CamYaw);
	const double Quake = Sim->Shake * Sim->Shake;
	Sim->Shake = FMath::Max(0.0, Sim->Shake - Dt * 2.2);
	const double Jx = (FMath::Sin(Clock * 71.0) * 0.5 + FMath::Sin(Clock * 113.0) * 0.5) * (Quake * 0.35 + Bo * 0.018 + V * 0.00022);
	const double Jy = FMath::Sin(Clock * 97.0) * (Quake * 0.25 + Bo * 0.014 + V * 0.0002);
	CamRoll = FMath::Lerp(CamRoll, FMath::Clamp(Car.W * V * -0.00075, -0.05, 0.05), FMath::Min(1.0, Dt * 4.0));

	const bool bInside = CamMode == 2;
	if (CarBody[0]->IsVisible() == bInside)
	{
		CarBase[0]->SetVisibility(!bInside, true);
	}
	if (bInside)
	{
		const double A = FMath::Sin(Car.H);
		const double B = FMath::Cos(Car.H);
		const FVector Eye = ToUE(Car.X + A * 0.75, Car.Y + 1.12 + Jy, Car.Z + B * 0.75);
		const double Tx = Car.X + A * 12.0;
		const double Tz = Car.Z + B * 12.0;
		const FVector Aim = ToUE(Tx, Sim->T.HAtS(Tx, Tz, Car.Seg + 8) + 0.85, Tz);
		Camera->SetWorldLocationAndRotation(Eye, (Aim - Eye).Rotation());
	}
	else
	{
		const double Back = (CamMode == 1 ? 8.6 : 6.1) + Bo * 0.9 - Car.Acc * 0.014;
		const double High = CamMode == 1 ? 3.1 : 2.05;
		double X = Car.X - S * Back;
		double Z = Car.Z - K * Back;
		// 不要穿過護欄
		const NRSim::FNear Near = Sim->T.Near(X, Z, Car.Seg);
		const double Limit = Sim->T.W[Near.I] - 0.15;
		if (FMath::Abs(Near.O) > Limit)
		{
			const double Over = (FMath::Abs(Near.O) - Limit) * (Near.O > 0.0 ? 1.0 : -1.0);
			X += FMath::Cos(Sim->T.H[Near.I]) * Over;
			Z -= FMath::Sin(Sim->T.H[Near.I]) * Over;
		}
		const double Ground = Sim->T.HAtS(X, Z, Near.I) + 1.0;
		const double Y = FMath::Max(Car.Y + High, Ground);
		CamHeight = bCut ? Y : FMath::Lerp(CamHeight, Y, 1.0 - FMath::Exp(-Dt * 7.0));
		CamHeight = FMath::Max(CamHeight, Ground);
		const FVector Eye = ToUE(X + K * Jx, CamHeight + Jy, Z - S * Jx);
		const FVector Aim = ToUE(Car.X + S * 5.0, Car.Y + 1.15 + Jy * 0.5, Car.Z + K * 5.0);
		FRotator Look = (Aim - Eye).Rotation();
		Look.Roll = -FMath::RadiansToDegrees(CamRoll);
		Camera->SetWorldLocationAndRotation(Eye, Look);
	}
	Camera->SetFieldOfView(Wide(FMath::Clamp(CamFov, 30.0, 95.0)));
	bCameraCut = false;
	Post.MotionBlurAmount = static_cast<float>(FMath::Clamp((V - 14.0) / 60.0, 0.0, 0.18) + Bo * 0.06);
	Post.MotionBlurMax = 4.f;
	Post.SceneFringeIntensity = static_cast<float>(Bo * 0.9);
}

void ANRPawn::DrawSound(const NRSim::FCar& Car)
{
	const bool bOn = Screen == ENRScreen::Race && !(bShots && !bShotAction);
	const double V = Car.V();
	const double Gears[6] = { 0, 11, 20, 30, 40, 72 };
	int32 Gear = 0;
	while (Gear < 4 && V > Gears[Gear + 1])
	{
		++Gear;
	}
	const double Rev = Sim->Phase == NRSim::PhCount ? (Sim->Key.bUp ? 0.55 + FMath::Sin(Clock * 9.0) * 0.06 : 0.15) : FMath::Clamp((V - Gears[Gear]) / (Gears[Gear + 1] - Gears[Gear]), 0.0, 1.0);
	const double Throttle = Sim->Key.bDn ? 0.2 : 1.0;
	const double Skid = Car.Dr ? FMath::Min(1.0, FMath::Abs(Car.Be) * 1.8) : 0.0;
	Synth->Master.store(bMute ? 0.f : 0.6f);
	Synth->EngineHz.store(static_cast<float>(46.0 + Rev * 74.0 + Gear * 7 + (Car.Nt > 0.0 ? 12.0 : 0.0)));
	Synth->EngineCut.store(static_cast<float>(320.0 + Rev * 1200.0 + Throttle * 420.0));
	Synth->MusicPause.store(Screen == ENRScreen::Pause);
	const double Duck = bMusic && Music.IsOn() ? 0.62 : 1.0; // 有配樂時引擎和風聲小一點
	Synth->EngineVol.store(bOn ? static_cast<float>((0.075 + Throttle * 0.06) * Duck) : 0.f);
	Synth->WindVol.store(bOn ? static_cast<float>(V / 60.0 * 0.28 * Duck) : 0.f);
	Synth->SkidVol.store(bOn ? static_cast<float>(Skid * 0.36) : 0.f);
	Synth->SkidHz.store(static_cast<float>(1250.0 + V * 12.0 + FMath::Abs(Car.Be) * 300.0));
	Synth->BoostVol.store(!bOn ? 0.f : Car.Nt > 0.0 ? 0.3f : Car.Mini > 0.0 ? 0.16f : 0.f);
}

// ---------- 自動截圖、效能 ----------

void ANRPawn::PlaceForShot(const FNRShot& Shot)
{
	NRSim::FSim& Run = *Sim;
	Run.StartRace(false, 1);
	Run.Phase = NRSim::PhRace;
	const double Gaps[4] = { 0.0, 9.0, 16.0, 24.0 };
	const double Sides[4] = { -1.2, 1.6, -1.5, 1.2 };
	for (int32 Index = 0; Index < 4; ++Index)
	{
		NRSim::FCar& Car = Run.E[Index];
		const double S = FMath::Clamp(static_cast<double>(Shot.S) + Gaps[Index], 8.0, NRSim::FTrack::TN - 12.0);
		Run.Put(Car, S, Sides[Index] + Shot.Side);
		Car.S = S;
		Car.Prog = S - NRSim::FTrack::START;
		Car.Vx = FMath::Sin(Car.H) * 0.5;
		Car.Vz = FMath::Cos(Car.H) * 0.5;
		bCarSnap[Index] = true;
	}
	Run.Shake = 0.0;
	bCameraCut = true;
	LandmarkLeft = PopLeft = ToastLeft = 0.f;
}

void ANRPawn::TickShots(float DeltaSeconds)
{
	ShotTimer += DeltaSeconds;
	if (!bShotAction)
	{
		const float Warm = ShotIndex == 0 ? 45.f : 6.f; // 第一張要等著色器和 Lumen 算完
		if (!bShotTaken && ShotTimer > Warm)
		{
			FScreenshotRequest::RequestScreenshot(Folder() / TEXT("shots") / (ShotPrefix + ShotList[ShotIndex].Name + TEXT(".png")), false, false);
			bShotTaken = true;
			ShotTimer = 0.f;
			return;
		}
		if (bShotTaken && ShotTimer > 1.5f)
		{
			bShotTaken = false;
			ShotTimer = 0.f;
			++ShotIndex;
			if (ShotIndex < ShotList.Num())
			{
				PlaceForShot(ShotList[ShotIndex]);
				return;
			}
			// 接著真的跑一場，拍行進中的畫面
			bShotAction = true;
			ShotIndex = 0;
			StartRace();
		}
		return;
	}
	const float Marks[] = { 90.f, 330.f, 700.f, 1010.f, 1330.f, 1560.f, 1800.f, 2020.f, 2350.f };
	if (ShotIndex < static_cast<int32>(UE_ARRAY_COUNT(Marks)))
	{
		if (Sim->E[0].S > Marks[ShotIndex])
		{
			FScreenshotRequest::RequestScreenshot(Folder() / TEXT("shots") / (ShotPrefix + FString::Printf(TEXT("run_%d.png"), ShotIndex)), false, false);
			++ShotIndex;
			ShotTimer = 0.f;
		}
		else if (ShotTimer > 180.f)
		{
			QuitGame();
		}
	}
	else if (ShotTimer > 3.f)
	{
		QuitGame();
	}
}

void ANRPawn::TickPerf()
{
	const double Now = FPlatformTime::Seconds();
	const float Frame = static_cast<float>(Now - PerfLast);
	const bool bFirst = PerfLast <= 0.0;
	PerfLast = Now;
	if (bFirst)
	{
		return;
	}
	if (Sim->Phase == NRSim::PhRace && Sim->RaceT > 2.0)
	{
		PerfTimes.Add(Frame);
		PerfPlaces.Add(static_cast<float>(Sim->E[0].S));
	}
	if (Sim->Phase != NRSim::PhDone && Sim->RaceT < 240.0)
	{
		return;
	}
	PerfTail += Frame;
	if (PerfTail < 1.f || PerfTimes.Num() == 0)
	{
		return;
	}
	bPerf = false;
	double Sum = 0.0;
	TArray<float> Sorted = PerfTimes;
	Sorted.Sort();
	for (float One : PerfTimes)
	{
		Sum += One;
	}
	const int32 Worst = FMath::Max(1, Sorted.Num() / 100);
	double Slow = 0.0;
	for (int32 Index = 0; Index < Worst; ++Index)
	{
		Slow += Sorted[Sorted.Num() - 1 - Index];
	}
	double PartTime[11] = {};
	int32 PartCount[11] = {};
	for (int32 Index = 0; Index < PerfTimes.Num(); ++Index)
	{
		const int32 Part = FMath::Clamp(static_cast<int32>(PerfPlaces[Index] / 250.f), 0, 10);
		PartTime[Part] += PerfTimes[Index];
		++PartCount[Part];
	}
	FString Parts;
	for (int32 Part = 0; Part < 11; ++Part)
	{
		Parts += FString::Printf(TEXT("%s%.1f"), Part ? TEXT(", ") : TEXT(""), PartTime[Part] > 0.0 ? PartCount[Part] / PartTime[Part] : 0.0);
	}
	const FString Text = FString::Printf(TEXT("{\"fps\": %.1f, \"low1\": %.1f, \"frames\": %d, \"quality\": %d, \"time\": %.2f, \"fps_per_250m\": [%s]}\n"),
		Sum > 0.0 ? PerfTimes.Num() / Sum : 0.0, Slow > 0.0 ? Worst / Slow : 0.0, PerfTimes.Num(), Quality, Sim->E[0].Done, *Parts);
	FFileHelper::SaveStringToFile(Text, *(Folder() / FString::Printf(TEXT("perf_q%d.json"), Quality)));
	FFileHelper::SaveStringToFile(Text, *(Folder() / TEXT("perf.json")));
	QuitGame();
}
