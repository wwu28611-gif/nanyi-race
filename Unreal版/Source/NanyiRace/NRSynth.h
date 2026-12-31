#pragma once

#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "NRMusic.h"
#include <atomic>
#include "NRSynth.generated.h"

// 引擎、風、甩尾、氮氣、碰撞全部用算的，不需要音檔
UCLASS()
class NANYIRACE_API UNRSynth : public USynthComponent
{
	GENERATED_BODY()

public:
	// 每一格更新，聲音執行緒會自己慢慢追上去
	std::atomic<float> EngineHz{ 46.f };
	std::atomic<float> EngineCut{ 700.f };
	std::atomic<float> EngineVol{ 0.f };
	std::atomic<float> WindVol{ 0.f };
	std::atomic<float> SkidVol{ 0.f };
	std::atomic<float> SkidHz{ 1300.f };
	std::atomic<float> BoostVol{ 0.f };
	std::atomic<float> Master{ 0.6f };

	// 配樂：檔案在 Content/Race/Music，缺檔就安靜略過
	std::atomic<double> MusicRate{ 1.0 };
	std::atomic<double> MusicPos{ 0.0 };
	std::atomic<bool> MusicLooped{ false };
	std::atomic<bool> MusicMoving{ false };
	std::atomic<bool> MusicPause{ false };
	bool LoadMusic(bool bBack, NRMusic::FCue& OutCue);
	void MusicStart();
	void MusicJump(double From, double To);
	void MusicHit();
	void MusicStop();

	void Thud(float Volume) { Shot(0, Volume, 0.f, 0.27f); }
	void Hit(int32 Kind, float Speed); // 錄音撞擊聲，檔案在 Content/Race/Sfx
	void Drum(float Volume) { Shot(1, Volume, 0.f, 0.85f); Shot(0, Volume * 0.4f, 0.f, 0.27f); }
	void Boost(float Volume) { Shot(2, Volume, 0.f, 0.95f); }
	void Beep(float Hz, float Seconds) { Shot(3, 0.13f, Hz, Seconds); }

protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;

private:
	struct FVoice
	{
		int32 Kind = 0;
		float Volume = 0.f;
		float Hz = 0.f;
		float Length = 0.f;
		float Time = 0.f;
		float Phase = 0.f;
		float Low = 0.f;
		float Band = 0.f;
		bool bOn = false;
		const int16* Pcm = nullptr;
		int32 PcmNum = 0;
		double Pos = 0.0;
	};
	struct FFilter
	{
		float Low = 0.f;
		float Band = 0.f;
	};

	using FSongData = TSharedPtr<TArray<uint8>, ESPMode::ThreadSafe>;
	FSongData Songs[2]; // 0 去程、1 回程，只在遊戲執行緒讀寫
	NRMusic::FCue SongCue[2];
	bool bSongTried[2] = { false, false };
	int32 SongNow = 0;
	FSongData PlayingData; // 只在聲音執行緒使用
	NRMusic::FPlayer Player;

	enum { SfWallL, SfCrashM, SfCrashH, SfCar, SfLand, SfPla, SfObs, SfWood0, SfWood1, SfWood2, SfWood3, SfNum };
	TArray<uint8> Sfx[SfNum]; // 讀完就不再改，聲音執行緒只讀
	bool bSfxTried = false;
	double LastHit = -9.0, LastBig = -9.0;
	int32 LastWood = -1;
	void LoadSfx();
	void PlaySfx(int32 Id, float Volume, float Pitch);
	void Shot(int32 Kind, float Volume, float Hz, float Seconds);
	float Noise();

	static constexpr int32 VoiceNum = 12;
	FVoice Voices[VoiceNum];
	int32 NextVoice = 0;
	FFilter EngineFilter, WindFilter, SkidFilterA, SkidFilterB, BoostFilter;
	float Rate = 48000.f;
	float PhaseA = 0.f, PhaseB = 0.f, PhaseC = 0.f;
	float CurHz = 46.f, CurCut = 700.f, CurEngine = 0.f, CurWind = 0.f, CurSkid = 0.f, CurSkidHz = 1300.f, CurBoost = 0.f, CurMaster = 0.f;
	uint32 NoiseSeed = 12345u;
};
