#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "NRMusic.h"
#include "NRPawn.generated.h"

class APlayerController;
class UCameraComponent;
class UInstancedStaticMeshComponent;
class USpotLightComponent;
class UMaterialInstanceDynamic;
class UNRSynth;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FNRHost;
namespace NRSim
{
	class FSim;
	struct FCar;
}

enum class ENRScreen : uint8 { Menu, Race, Pause, Result };
enum class ENRItem : uint8 { Go, Dir, Mode, Diff, Time, Rain, Quality, Sound, Quit, Resume, Restart, Home };

// 觸控按鈕。順序就是編號
enum class ENRPad : uint8 { Left, Right, Drift, Nitro, Brake, Reset, View, Pause, Num };

struct FNRPad
{
	FVector2D Center = FVector2D::ZeroVector;
	float Radius = 0.f;
	const TCHAR* Label = TEXT("");
};

struct FNRRow
{
	ENRItem Item = ENRItem::Go;
	FString Label;
	FString Value; // 空字串代表是按鈕
};

struct FNRPuff
{
	FVector Pos = FVector::ZeroVector; // 網頁座標（公尺），Z 是高度
	FVector Vel = FVector::ZeroVector;
	float Size = 0.f;
	float Life = 0.f;
	float Total = 1.f;
	float Alpha = 0.f;
	float Spin = 0.f;
	float Spark = 0.f;
};

struct FNRSkid
{
	bool bHas = false;
	FVector Pos = FVector::ZeroVector;
	float Alpha = 0.f;
	float Travel = 0.f;
};

struct FNRShot
{
	FString Name;
	float S = 0.f;
	float Side = 0.f;
};

// 玩家本體：裡面跑整場比賽的模擬，把車、障礙物、煙、鏡頭畫出來
UCLASS()
class NANYIRACE_API ANRPawn : public APawn
{
	GENERATED_BODY()

public:
	ANRPawn();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	// 給畫面用
	const NRSim::FSim* GetSim() const { return Sim; }
	ENRScreen GetScreen() const { return Screen; }
	const TArray<FNRRow>& GetRows() const { return Rows; }
	int32 GetSelected() const { return Selected; }
	const FString& GetPopText() const { return PopText; }
	float GetPopLeft() const { return PopLeft; }
	const FString& GetToastText() const { return ToastText; }
	float GetToastLeft() const { return ToastLeft; }
	const FString& GetLandmarkText() const { return LandmarkText; }
	float GetLandmarkLeft() const { return LandmarkLeft; }
	float GetBest() const { return Best; }
	bool IsNewBest() const { return bNewBest; }
	bool IsShooting() const { return bShots; }
	float GetFps() const { return Fps; }
	bool ShowFps() const { return bShowFps; }
	bool IsTouch() const { return bTouch; }
	bool IsPadDown(int32 Index) const { return bPadNow[Index]; }
	static FNRPad GetPad(int32 Index, float Width, float Height);
	static FLinearColor CarColor(int32 Index);

	// 模擬裡發生的事
	void OnPop(int32 Kind, float Amount);
	void OnToast(int32 Kind);
	void OnLandmark(int32 Index);
	void OnFinished();
	void OnThud(float Volume);
	void OnDrum(float Volume);
	void OnHit(int32 Kind, float Speed);
	void OnBoost(float Volume);
	void OnBeep(float Hz, float Seconds);
	void OnCameraReset() { bCameraCut = true; }
	void AddPuff(const FVector& Pos, const FVector& Vel, float Size, float Life, float Alpha, float Spark);

private:
	void BuildCars();
	void BuildObstacles();
	void BuildFx();
	void LoadSave();
	void WriteSave();
	void SetScreen(ENRScreen NewScreen);
	void RefreshRows();
	void Activate(ENRItem Item, int32 Direction);
	void StartRace();
	void GoHome();
	void LoadDirection(bool bBack);
	void ApplyQuality();
	void ApplyLook(); // 時段和天氣
	void DrawRain(float DeltaSeconds);
	void ReadInput();
	void MenuInput(APlayerController* PC);
	void RaceInput(APlayerController* PC);
	void NextCamera();
	void ReadTouch(APlayerController* PC);
	void TuneResolution(float DeltaSeconds);
	void DrawCar(const NRSim::FCar& Car, int32 Index, float DeltaSeconds);
	void DrawObstacles(float DeltaSeconds);
	void DrawFx(float DeltaSeconds);
	void DrawCamera(const NRSim::FCar& Car, float DeltaSeconds);
	void DrawSound(const NRSim::FCar& Car);
	void ResetMusic();
	void TickMusic(double Dt);
	void AddSkid(FNRSkid& Skid, const FVector& Pos, float Alpha);
	void TickShots(float DeltaSeconds);
	void TickPerf();
	void PlaceForShot(const FNRShot& Shot);
	void QuitGame();
	float GetAspect() const;
	APlayerController* GetPC() const;
	UStaticMesh* FindMesh(const TCHAR* Path) const;
	UStaticMeshComponent* AddMesh(UStaticMesh* Mesh, USceneComponent* Parent, bool bShadow);
	void AddCarKit(UStaticMeshComponent* Shell, UStaticMesh* Cube, UStaticMesh* Cylinder, bool bPlate);
	UInstancedStaticMeshComponent* AddInstanced(UStaticMesh* Mesh, bool bShadow, int32 CustomFloats);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Root;
	UPROPERTY(Transient) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(Transient) TObjectPtr<UNRSynth> Synth;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> CarBase;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> CarBody;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> CarWheel; // 每台四顆：左前、右前、左後、右後
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> CarFlame; // 每台兩支
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> CarBrake;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> CarPaint;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> BoostLight;
	UPROPERTY(Transient) TArray<TObjectPtr<USpotLightComponent>> HeadLights;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> WetMats;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> LampMats;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> RainMesh;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> ObsMesh; // 索引是障礙物種類
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> LoosePart; // 跳台、加速帶，換方向時重建
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> DrumMesh;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> PuffMesh;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> SkidMesh;

	NRSim::FSim* Sim = nullptr;
	FNRHost* Host = nullptr;
	NRMusic::FDirector Music;
	bool bMusic = false;
	int32 MusicWait = 0; // 剛下開始播放的指令，等聲音執行緒跟上

	ENRScreen Screen = ENRScreen::Menu;
	TArray<FNRRow> Rows;
	int32 Selected = 0;
	bool bBackDir = false;
	bool bSolo = false;
	int32 Diff = 1;
	int32 Quality = 2; // 0 低配 1 順暢 2 高 3 極致
	int32 Tod = 1; // 0 白天 1 傍晚 2 晚上
	bool bRain = false;
	bool bLookReady = false;
	TArray<FVector> RainPos;
	TArray<FTransform> RainTransforms;
	FString ShotPrefix;
	bool bMute = false;
	int32 CamMode = 0;
	float BestGo = 0.f;
	float BestBack = 0.f;
	float Best = 0.f;
	bool bNewBest = false;

	FString PopText;
	FString ToastText;
	FString LandmarkText;
	float PopLeft = 0.f;
	float ToastLeft = 0.f;
	float LandmarkLeft = 0.f;
	float ResultWait = 0.f;
	float Fps = 0.f;
	bool bShowFps = false;

	double Accum = 0.0;
	double Clock = 0.0;
	bool bCameraCut = true;
	double CamYaw = 0.0;
	double CamFov = 62.0;
	double CamHeight = 0.0;
	double CamRoll = 0.0;
	int32 MenuShot = -1;

	FVector CarUp[4];
	double CarRoll[4] = {};
	double CarPitch[4] = {};
	double CarSpin[4] = {};
	bool bCarSnap[4] = {};
	FVector WheelPos[4];
	double WheelRadius = 0.395;
	FVector WheelMeshScale = FVector::OneVector;
	FVector BodyScale = FVector::OneVector;
	FVector BodyOffset = FVector::ZeroVector;
	bool bRealWheel = false;

	TArray<int32> ObsSlot; // 每個障礙物在自己那組裡的編號
	FVector ObsScale[5];
	double ObsLift[5] = {};
	double DrumScale = 1.0;

	TArray<FNRPuff> Puffs;
	int32 NextPuff = 0;
	TArray<FTransform> PuffTransforms;
	int32 NextSkid = 0;
	FNRSkid Skids[4][2];

	bool bTouch = false;
	bool bMobile = false;
	bool bPadNow[static_cast<int32>(ENRPad::Num)] = {};
	bool bPadWas[static_cast<int32>(ENRPad::Num)] = {};
	bool bTapWas = false;
	FVector2D TapAt = FVector2D(-1.0, -1.0); // 這一格剛按下的位置，沒有就是負的
	int32 ResPercent = 100;
	float ResWait = 0.f;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SkyMat;
	float PadUp = 0.f;
	bool bPadMode = false;
	bool bStickHeld = false;
	FVector2D LastMouse = FVector2D(-1.0, -1.0);

	bool bBot = false;
	bool bShots = false;
	bool bPerf = false;
	TArray<FNRShot> ShotList;
	int32 ShotIndex = -1;
	float ShotTimer = 0.f;
	bool bShotTaken = false;
	bool bShotAction = false;
	TArray<float> PerfTimes;
	TArray<float> PerfPlaces;
	double PerfLast = 0.0;
	float PerfTail = 0.f;
};
