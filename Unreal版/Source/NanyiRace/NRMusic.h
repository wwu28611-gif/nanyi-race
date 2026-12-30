// 配樂。FDirector：看離終點還有幾秒，決定何時開始放、要不要跳接。FPlayer：真的把聲音算出來。都不依賴 Unreal，可以單獨編譯測試。
#pragma once

#include <cmath>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace NRMusic
{
// 單位都是秒（音檔裡的位置）。JA、JB 是可以互相跳接的兩個點，沒有就是 -1
struct FCue
{
	double T0 = 0, JA = -1, JB = -1, LS = 0, LE = 0, HIT = 0, END = 0;
	bool Good() const { return LE > LS && LS > T0 && HIT > T0 && END > HIT; }
	bool CanJump() const { return JA > T0 && JB > JA && JB < LE; }

	static double Find(const char* Text, const char* Key, double Default)
	{
		const char* At = std::strstr(Text, Key); if (!At) return Default;
		At = std::strchr(At, ':'); if (!At) return Default;
		do { ++At; } while (*At == ' ');
		return (*At == '-' || (*At >= '0' && *At <= '9')) ? std::strtod(At, nullptr) : Default;
	}
	void Parse(const char* Text)
	{
		T0 = Find(Text, "\"T0\"", 0); JA = Find(Text, "\"JA\"", -1); JB = Find(Text, "\"JB\"", -1); LS = Find(Text, "\"LS\"", 0); LE = Find(Text, "\"LE\"", 0); HIT = Find(Text, "\"HIT\"", 0); END = Find(Text, "\"END\"", 0);
	}
};

struct FDirector
{
	enum EState { Wait, Play, Hold, Done };
	FCue Q;
	EState State = Wait;
	double Pos = 0, Rate = 1, K = 1, KBest = 0;
	bool bJump = false, bLive = false;
	double JumpFrom = 0, JumpTo = 0; int Back = 0;
	std::vector<double> Cum; int Start = 0, Fin = 1;

	// 理想時間表：每一公尺照目標速度要花幾秒
	void Build(const std::vector<double>& VT, int InStart, int InFin)
	{
		Start = InStart; Fin = InFin; Cum.assign(VT.size(), 0.0); double V = 0;
		for (size_t I = 1; I < VT.size(); I++)
		{
			const bool bAfter = static_cast<int>(I) > Start;
			if (bAfter) V = std::sqrt(V * V + 18.0);
			const double M = VT[I] < 46 ? VT[I] : 46;
			if (V > M || V <= 0) V = M;
			if (!bAfter) V = 0;
			Cum[I] = Cum[I - 1] + (V > 0 ? 1 / V : 0);
		}
	}
	double Ideal() const { return Cum[static_cast<size_t>(Fin)] - Cum[static_cast<size_t>(Start)]; }
	void Reset(double BestTime)
	{
		State = Wait; Pos = Q.T0; Rate = 1; bJump = false; bLive = false; Back = 0;
		KBest = BestTime > 0 ? BestTime / Ideal() : 1.06; if (KBest > 1.6) KBest = 1.6;
		K = KBest;
	}
	double Eta(double S) const
	{
		const double A = S < Start ? Start : S > Fin ? Fin : S; const size_t I = static_cast<size_t>(A);
		const double C = Cum[I] + (I + 1 < Cum.size() ? (Cum[I + 1] - Cum[I]) * (A - static_cast<double>(I)) : 0);
		return (Cum[static_cast<size_t>(Fin)] - C) * K;
	}
	bool IsOn() const { return State == Play || State == Hold; }
	// 播放器實際放到哪裡，以它為準，畫面卡頓也不會走調
	void Sync(double RealPos, bool bLooped)
	{
		if (!IsOn()) return;
		bLive = true;
		if (bJump && std::fabs(RealPos - JumpTo) < std::fabs(RealPos - JumpFrom)) bJump = false;
		Pos = RealPos;
		if (bLooped) { State = Hold; Rate = 1; }
	}
	// 每一格呼叫；回傳 true 表示這一格要開始放
	bool Tick(double S, double Elapsed, double Dt)
	{
		if (State == Done || S < Start || !Q.Good()) return false;
		const double Gone = Cum[static_cast<size_t>(S > Fin ? Fin : S)] - Cum[static_cast<size_t>(Start)];
		if (Gone > 4)
		{
			double Now = Elapsed / Gone; Now = Now < .7 ? .7 : Now > 2 ? 2 : Now;
			const double W = Gone / (Gone + 14); K += (KBest * (1 - W) + Now * W - K) * (1 - std::exp(-Dt * 1.5));
		}
		const double E = Eta(S);
		if (State == Wait)
		{
			if (E > Q.HIT - Q.T0 - .6) return false;
			State = Play; Pos = Q.T0; return true;
		}
		if (State == Play)
		{
			const double Left = Q.HIT - .6 - Pos; double Want = Left / (E > .5 ? E : .5); Want = Want < .975 ? .975 : Want > 1.025 ? 1.025 : Want;
			Rate += (Want - Rate) * (1 - std::exp(-Dt * .8));
			if (!bJump && Q.CanJump())
			{
				if (Pos < Q.JA - .15 && Pos > Q.JA - .6 && E < Left - 7) { bJump = true; JumpFrom = Q.JA; JumpTo = Q.JB; }
				else if (Pos < Q.JB - .15 && Pos > Q.JB - .6 && E > Left + 7 && Back < 3) { bJump = true; JumpFrom = Q.JB; JumpTo = Q.JA; Back++; }
			}
			if (!bLive)
			{
				const double Old = Pos; Pos += Rate * Dt;
				if (bJump && Old < JumpFrom && Pos >= JumpFrom) { Pos += JumpTo - JumpFrom; bJump = false; }
				if (Pos >= Q.LE) { State = Hold; Rate = 1; }
			}
		}
		return false;
	}
};

// 只在聲音執行緒使用。資料是 16 位元、立體聲、44100
struct FPlayer
{
	struct FHead
	{
		double Pos = 0; float Gain = 0, Goal = 0, Step = 0; bool bOn = false;
		void Fade(float InGoal, double Seconds, double OutRate) { Goal = InGoal; const double N = Seconds * OutRate; Step = static_cast<float>(1.0 / (N < 1 ? 1 : N)); }
	};
	const short* Data = nullptr; long long Frames = 0; FCue Q;
	FHead Body, Old, Tail;
	bool bJump = false, bPublish = false; double JumpFrom = 0, JumpTo = 0; int Loops = 0; float Hush = 1;

	void Start(const short* InData, long long InFrames, const FCue& InQ, double OutRate)
	{
		Data = InData; Frames = InFrames; Q = InQ; Old.bOn = Tail.bOn = false; bJump = false; Loops = 0; bPublish = true;
		Body = FHead(); Body.Pos = Q.T0; Body.bOn = Data && Frames > 1; Body.Fade(1, .03, OutRate);
	}
	void Jump(double From, double To) { if (Body.bOn && bPublish) { bJump = true; JumpFrom = From; JumpTo = To; } }
	void Hit(double OutRate)
	{
		if (!Data) return;
		bPublish = bJump = false; Body.Fade(0, .03, OutRate); Old.Fade(0, .03, OutRate);
		Tail = FHead(); Tail.Pos = Q.HIT - .012; Tail.bOn = true; Tail.Fade(1, .008, OutRate);
	}
	void Stop(double OutRate) { bPublish = bJump = false; Body.Fade(0, .25, OutRate); Old.Fade(0, .25, OutRate); Tail.Fade(0, .25, OutRate); }
	bool Busy() const { return Body.bOn || Old.bOn || Tail.bOn; }

	void Read(FHead& H, double Advance, float& L, float& R) const
	{
		if (!H.bOn) return;
		const double F = H.Pos * 44100.0; const long long I = static_cast<long long>(F);
		if (I < 0 || I + 1 >= Frames) { H.bOn = false; return; }
		const float T = static_cast<float>(F - static_cast<double>(I)); const short* P = Data + I * 2; const float G = H.Gain / 32768.f;
		L += (static_cast<float>(P[0]) + static_cast<float>(P[2] - P[0]) * T) * G; R += (static_cast<float>(P[1]) + static_cast<float>(P[3] - P[1]) * T) * G;
		H.Pos += Advance;
		if (H.Gain < H.Goal) { H.Gain += H.Step; if (H.Gain > H.Goal) H.Gain = H.Goal; }
		else if (H.Gain > H.Goal) { H.Gain -= H.Step; if (H.Gain <= H.Goal) H.Gain = H.Goal; }
		if (H.Gain <= 0 && H.Goal <= 0) H.bOn = false;
	}
	void Next(double Speed, bool bPause, double OutRate, float& L, float& R)
	{
		if (!Busy()) return;
		const float Edge = static_cast<float>(1.0 / (.012 * OutRate));
		if (bPause) { Hush -= Edge; if (Hush <= 0) { Hush = 0; return; } } else { Hush += Edge; if (Hush > 1) Hush = 1; }
		const double Dt = 1.0 / OutRate; float A = 0, B = 0;
		Read(Body, Dt * Speed, A, B); Read(Old, Dt * Speed, A, B); Read(Tail, Dt, A, B);
		if (Body.bOn && bPublish)
		{
			if (bJump && Body.Pos >= JumpFrom)
			{
				bJump = false; const double Over = Body.Pos - JumpFrom;
				if (Over < .1) { Old = Body; Old.Fade(0, .04, OutRate); Body.Pos = JumpTo + Over; Body.Gain = 0; Body.Fade(1, .04, OutRate); }
			}
			if (Body.Pos >= Q.LE) { Body.Pos -= Q.LE - Q.LS; ++Loops; }
		}
		L += A * Hush; R += B * Hush;
	}
};
}
