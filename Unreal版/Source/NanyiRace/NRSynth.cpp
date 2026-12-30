#include "NRSynth.h"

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
	NumChannels = 1;
	Rate = static_cast<float>(FMath::Max(8000, SampleRate));
	return true;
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

	for (int32 Index = 0; Index < NumSamples; ++Index)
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
		OutAudio[Index] = FMath::Tanh(Out * CurMaster);
	}
	return NumSamples;
}
