#include "NRSynth.h"

#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace NRSynthDetail
{
	// 狀態變數濾波器：回傳低通，順便更新帶通
	float Filter(float In, float& Low, float& Band, float Hz, float Damp, float Rate)
	{
		const float F = FMath::Min(1.2f, 2.f * FMath::Sin(UE_PI * FMath::Min(Hz, Rate * 0.16f) / Rate));
		Low += F * Band;
		const float High = In - Low - Damp * Band;
		Band += F * High;
		return Low;
	}
}

bool UNRSynth::Init(int32& SampleRate)
{
	NumChannels = 2;
	Rate = static_cast<float>(FMath::Max(8000, SampleRate));
	return true;
}

bool UNRSynth::LoadMusic(bool bBack, NRMusic::FCue& OutCue)
{
	SongNow = bBack ? 1 : 0;
	if (!bSongTried[SongNow])
	{
		bSongTried[SongNow] = true;
		const FString Folder = FPaths::ProjectContentDir() / TEXT("Race/Music");
		const FString Name = bBack ? TEXT("yao") : TEXT("go");
		TArray<uint8> Text;
		FSongData Data = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>();
		if (FFileHelper::LoadFileToArray(Text, *(Folder / (TEXT("cue_") + Name + TEXT(".json"))), FILEREAD_Silent)
			&& FFileHelper::LoadFileToArray(*Data, *(Folder / (Name + TEXT(".raw"))), FILEREAD_Silent))
		{
			Text.Add(0);
			SongCue[SongNow].Parse(reinterpret_cast<const char*>(Text.GetData()));
			if (SongCue[SongNow].Good())
			{
				Songs[SongNow] = Data;
			}
		}
		if (!Songs[SongNow].IsValid())
		{
			UE_LOG(LogTemp, Warning, TEXT("NR music missing: %s"), *Name);
		}
	}
	OutCue = Songs[SongNow].IsValid() ? SongCue[SongNow] : NRMusic::FCue();
	return Songs[SongNow].IsValid();
}

void UNRSynth::MusicStart()
{
	const FSongData Data = Songs[SongNow];
	if (!Data.IsValid())
	{
		return;
	}
	const NRMusic::FCue Cue = SongCue[SongNow];
	MusicRate.store(1.0);
	SynthCommand([this, Data, Cue]()
	{
		PlayingData = Data;
		Player.Start(reinterpret_cast<const short*>(Data->GetData()), static_cast<long long>(Data->Num() / 4), Cue, static_cast<double>(Rate));
	});
}

void UNRSynth::MusicJump(double From, double To)
{
	SynthCommand([this, From, To]() { Player.Jump(From, To); });
}

void UNRSynth::MusicHit()
{
	const FSongData Data = Songs[SongNow];
	if (!Data.IsValid())
	{
		return;
	}
	const NRMusic::FCue Cue = SongCue[SongNow];
	SynthCommand([this, Data, Cue]()
	{
		if (!Player.Busy()) // 還沒開始放就衝線也要有最後一擊
		{
			PlayingData = Data;
			Player.Data = reinterpret_cast<const short*>(Data->GetData());
			Player.Frames = static_cast<long long>(Data->Num() / 4);
			Player.Q = Cue;
		}
		Player.Hit(static_cast<double>(Rate));
	});
}

void UNRSynth::MusicStop()
{
	SynthCommand([this]() { Player.Stop(static_cast<double>(Rate)); });
}

float UNRSynth::Noise()
{
	NoiseSeed = NoiseSeed * 1664525u + 1013904223u;
	return static_cast<float>(NoiseSeed >> 8) / 8388608.f - 1.f;
}

void UNRSynth::Shot(int32 Kind, float Volume, float Hz, float Seconds)
{
	SynthCommand([this, Kind, Volume, Hz, Seconds]()
	{
		FVoice& Voice = Voices[NextVoice];
		NextVoice = (NextVoice + 1) % VoiceNum;
		Voice = FVoice();
		Voice.Kind = Kind;
		Voice.Volume = Volume;
		Voice.Hz = Hz;
		Voice.Length = Seconds;
		Voice.bOn = true;
	});
}

int32 UNRSynth::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	const float Step = 1.f / Rate;
	const float Slow = 1.f - FMath::Exp(-Step / 0.06f);
	const float WantHz = EngineHz.load();
	const float WantCut = EngineCut.load();
	const float WantEngine = EngineVol.load();
	const float WantWind = WindVol.load();
	const float WantSkid = SkidVol.load();
	const float WantSkidHz = SkidHz.load();
	const float WantBoost = BoostVol.load();
	const float WantMaster = Master.load();

	const double SongSpeed = MusicRate.load();
	const bool bSongPause = MusicPause.load();
	const int32 NumFrames = NumSamples / 2;

	for (int32 Index = 0; Index < NumFrames; ++Index)
	{
		CurHz += (WantHz - CurHz) * Slow;
		CurCut += (WantCut - CurCut) * Slow;
		CurEngine += (WantEngine - CurEngine) * Slow;
		CurWind += (WantWind - CurWind) * Slow;
		CurSkid += (WantSkid - CurSkid) * Slow;
		CurSkidHz += (WantSkidHz - CurSkidHz) * Slow;
		CurBoost += (WantBoost - CurBoost) * Slow;
		CurMaster += (WantMaster - CurMaster) * Slow;

		PhaseA = FMath::Frac(PhaseA + CurHz * Step);
		PhaseB = FMath::Frac(PhaseB + CurHz * 0.5f * Step);
		PhaseC = FMath::Frac(PhaseC + CurHz * 2.01f * Step);
		const float Raw = (PhaseA * 2.f - 1.f) * 0.5f + (PhaseB < 0.5f ? 0.32f : -0.32f) + (PhaseC * 2.f - 1.f) * 0.16f;
		float Out = NRSynthDetail::Filter(FMath::Tanh(Raw * 2.4f), EngineFilter.Low, EngineFilter.Band, CurCut, 0.7f, Rate) * CurEngine;

		const float White = Noise();
		Out += NRSynthDetail::Filter(White, WindFilter.Low, WindFilter.Band, 520.f, 1.4f, Rate) * CurWind;
		if (CurSkid > 0.001f)
		{
			NRSynthDetail::Filter(White, SkidFilterA.Low, SkidFilterA.Band, CurSkidHz, 0.31f, Rate);
			NRSynthDetail::Filter(White, SkidFilterB.Low, SkidFilterB.Band, 820.f, 0.5f, Rate);
			Out += (SkidFilterA.Band * 0.31f + SkidFilterB.Band * 0.4f) * CurSkid;
		}
		if (CurBoost > 0.001f)
		{
			NRSynthDetail::Filter(White, BoostFilter.Low, BoostFilter.Band, 700.f, 1.2f, Rate);
			Out += BoostFilter.Band * CurBoost;
		}

		for (FVoice& Voice : Voices)
		{
			if (!Voice.bOn)
			{
				continue;
			}
			const float T = Voice.Time;
			if (Voice.Kind == 0)
			{
				Out += NRSynthDetail::Filter(White, Voice.Low, Voice.Band, 420.f, 1.4f, Rate) * Voice.Volume * 2.2f * FMath::Exp(-T * 22.f);
			}
			else if (Voice.Kind == 1)
			{
				Voice.Phase = FMath::Frac(Voice.Phase + (48.f + 72.f * FMath::Exp(-T * 7.f)) * Step);
				Out += FMath::Sin(Voice.Phase * UE_TWO_PI) * (0.9f * Voice.Volume + 0.1f) * FMath::Exp(-T * 6.f);
			}
			else if (Voice.Kind == 2)
			{
				const float Hz = T < 0.25f ? 300.f + 2300.f * T * 4.f : 600.f + 2000.f * FMath::Exp(-(T - 0.25f) * 5.f);
				NRSynthDetail::Filter(White, Voice.Low, Voice.Band, Hz, 1.2f, Rate);
				Out += Voice.Band * 0.55f * Voice.Volume * (T < 0.07f ? T / 0.07f : FMath::Exp(-(T - 0.07f) * 4.5f));
			}
			else
			{
				Voice.Phase = FMath::Frac(Voice.Phase + Voice.Hz * Step);
				Out += (Voice.Phase < 0.5f ? 1.f : -1.f) * Voice.Volume * (1.f - T / Voice.Length);
			}
			Voice.Time += Step;
			if (Voice.Time >= Voice.Length)
			{
				Voice.bOn = false;
			}
		}
		float SongL = 0.f;
		float SongR = 0.f;
		Player.Next(SongSpeed, bSongPause, static_cast<double>(Rate), SongL, SongR);
		OutAudio[Index * 2] = FMath::Tanh((Out + SongL * 1.05f) * CurMaster);
		OutAudio[Index * 2 + 1] = FMath::Tanh((Out + SongR * 1.05f) * CurMaster);
	}
	const bool bMoving = Player.bPublish && Player.Body.bOn;
	if (bMoving)
	{
		MusicPos.store(Player.Body.Pos);
		MusicLooped.store(Player.Loops > 0);
	}
	MusicMoving.store(bMoving);
	return NumSamples;
}
