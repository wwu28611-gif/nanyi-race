// 賽車手感、規則、對手、障礙物。照網頁版 game.js / head.js / obs.js 搬過來，單位是公尺、弧度，座標是網頁的 x、z（往上是 y）。
// 這個檔案不依賴 Unreal，可以單獨編譯測試。
#pragma once

#include <cmath>
#include <vector>
#include "NRTrackData.inl"

namespace NRSim
{
enum EPhase { PhMenu, PhCount, PhRace, PhDone };
enum EPop { PopNitro, PopMini, PopStart, PopPad, PopAir };
enum EToast { ToastWrong };
enum EObs { ObCrate, ObCone, ObTyre, ObBale, ObBar, ObNum };

inline double Clamp(double X, double A, double B) { return X < A ? A : X > B ? B : X; }
inline double Lerp(double A, double B, double T) { return A + (B - A) * T; }
inline double MinD(double A, double B) { return A < B ? A : B; }
inline double MaxD(double A, double B) { return A > B ? A : B; }
inline double Sign(double X) { return X > 0 ? 1.0 : X < 0 ? -1.0 : 0.0; }
inline double AngD(double A) { return std::atan2(std::sin(A), std::cos(A)); }
inline double Hyp(double A, double B) { return std::sqrt(A * A + B * B); }
inline double Smooth(double A, double B, double X) { X = Clamp((X - A) / (B - A), 0, 1); return X * X * (3 - 2 * X); }
inline int Rnd(double X) { return static_cast<int>(std::floor(X + 0.5)); }

// 聲音、煙、文字都交給外面做
struct IHost
{
	virtual ~IHost() {}
	virtual void Thud(double) {}
	virtual void Hit(int, double) {} // 0 牆 1 車 2 落地 3 障礙物（第二個數是速度）
	virtual void HitObs(int, double) {}
	virtual void Drum(double) {}
	virtual void Boost(double) {}
	virtual void Beep(double, double) {}
	virtual void Pop(EPop, double) {}
	virtual void Toast(EToast) {}
	virtual void Landmark(int) {}
	// Spark：0 煙、1 火花、2 以上是煙火（小數是顏色）
	virtual void Puff(double, double, double, double, double, double, double, double, double, double) {}
	virtual void ResetCamera() {}
	virtual void Finished() {}
};

struct FPos { double X, Z, H; };
struct FNear { int I; double F, O; };

struct FTrack
{
	static const int TN = NRData::TN;
	static const int START = 56;
	static const int FIN = NRData::TN - 62;
	bool bBack = false;
	std::vector<double> X, Z, W, H, K, RL, VT;

	static int Wrap(int I) { return I < 0 ? 0 : I > TN - 1 ? TN - 1 : I; }

	void Build(bool bInBack)
	{
		bBack = bInBack;
		X.assign(TN, 0); Z = X; W = X; H = X; K = X; RL = X; VT = X;
		for (int I = 0; I < TN; I++) { const int J = bBack ? TN - 1 - I : I; X[I] = NRData::TX[J]; Z[I] = NRData::TZ[J]; W[I] = NRData::TW[J]; }
		for (int I = 0; I < TN; I++) { const int A = Wrap(I + 1), B = Wrap(I - 1); H[I] = std::atan2(X[A] - X[B], Z[A] - Z[B]); }
		std::vector<double> Q(TN);
		for (int I = 0; I < TN; I++) Q[I] = -AngD(H[Wrap(I + 2)] - H[Wrap(I - 2)]) / 4;
		for (int I = 0; I < TN; I++) { double S = 0; for (int J = -4; J <= 4; J++) S += Q[Wrap(I + J)]; K[I] = S / 9; }
		// 走線：把路徑拉直，不超出路面
		std::vector<double> PX = X, PZ = Z, CX(TN), SX(TN);
		for (int I = 0; I < TN; I++) { CX[I] = -std::cos(H[I]); SX[I] = std::sin(H[I]); }
		for (int N = 0; N < 500; N++) for (int I = 0; I < TN; I++)
		{
			const int A = Wrap(I - 9), B = Wrap(I + 9);
			const double MX = (PX[A] + PX[B]) / 2, MZ = (PZ[A] + PZ[B]) / 2;
			const double O = Clamp((MX - X[I]) * CX[I] + (MZ - Z[I]) * SX[I], -W[I] + 1.7, W[I] - 1.7);
			RL[I] = Lerp(RL[I], O, .5); PX[I] = X[I] + CX[I] * RL[I]; PZ[I] = Z[I] + SX[I] * RL[I];
		}
		for (int I = 0; I < TN; I++)
		{
			const FPos A = At(I - 5, RL[Wrap(I - 5)]), B = At(I, RL[I]), C = At(I + 5, RL[Wrap(I + 5)]);
			const double Kk = std::fabs(AngD(std::atan2(C.X - B.X, C.Z - B.Z) - std::atan2(B.X - A.X, B.Z - A.Z))) / 5;
			VT[I] = MinD(60, std::sqrt(46 / MaxD(Kk, .008)));
		}
		for (int N = 0; N < 2; N++) for (int I = TN - 1; I >= 0; I--) { const double V = VT[Wrap(I + 1)]; VT[I] = MinD(VT[I], std::sqrt(V * V + 2 * 15)); }
	}
	FPos At(double S, double O = 0) const
	{
		const int I = static_cast<int>(std::floor(S)); const double F = S - I;
		const int A = Wrap(I), B = Wrap(I + 1);
		const double Hh = H[A] + AngD(H[B] - H[A]) * F;
		return { Lerp(X[A], X[B], F) - std::cos(Hh) * O, Lerp(Z[A], Z[B], F) + std::sin(Hh) * O, Hh };
	}
	FNear Near(double Px, double Pz, int Hint) const
	{
		double M = 1e18; int Kk = Wrap(Hint);
		for (int J = -14; J <= 14; J++) { const int I = Wrap(Hint + J); const double A = X[I] - Px, B = Z[I] - Pz, D = A * A + B * B; if (D < M) { M = D; Kk = I; } }
		const double S = std::sin(H[Kk]), C = std::cos(H[Kk]), Dx = Px - X[Kk], Dz = Pz - Z[Kk];
		return { Kk, Dx * S + Dz * C, -Dx * C + Dz * S };
	}
	// 橫斷面高度表：每公尺一排，左右各 10 公尺
	double RowH(int I, double O) const
	{
		if (bBack) { I = TN - 1 - I; O = -O; }
		const double U = Clamp(O + 10, 0, 19.9999); const int J = static_cast<int>(U); const float* R = NRData::HT + I * 21;
		return Lerp(R[J], R[J + 1], U - J);
	}
	double HAt(double Px, double Pz, int& Hint) const
	{
		const FNear R = Near(Px, Pz, Hint); Hint = R.I;
		const int B = Wrap(R.I + (R.F >= 0 ? 1 : -1));
		return Lerp(RowH(R.I, R.O), RowH(B, R.O), Clamp(std::fabs(R.F), 0, 1));
	}
	double HAtS(double Px, double Pz, int Hint) const { int Q = Hint; return HAt(Px, Pz, Q); }
};

struct FObs
{
	int T = 0, S = 0; double X = 0, Y = 0, Z = 0, H = 0, X0 = 0, Y0 = 0, Z0 = 0, H0 = 0, R = .6, So = 0; bool bHard = false; int Seg = 0;
	int St = 0; double Age = 0, Vx = 0, Vy = 0, Vz = 0, Rx = 0, Ry = 0, Rz = 0, A = 0, B = 0, C = 0, Wob = 0; bool bMoved = true;
};
struct FRampS { int S; double X, Z, H, W, L, Hh; };
struct FPadS { int S; double X, Z, H; };
struct FMovS { int S; double A, W, R, H, X, Y, Z, O, V; int St = 0; double Age = 0, Vx = 0, Vy = 0, Vz = 0, Sp = 0; };

struct FCar
{
	int I = 0; bool bMe = false, bOn = true, bAir = false, bHasLg = false, bNew = false;
	double X = 0, Z = 0, Y = 0, H = 0, Vx = 0, Vz = 0, St = 0, W = 0, DrT = 0, Be = 0, N = 0, Nt = 0, Mini = 0, Win = 0, S = 0, Prog = 0, Done = 0, Vy = 0, Acc = 0, Lvy = 0, Lg = 0, At = 0, O = 0, Sl = 0, Lane = 0, Sk = 1, Stk = 0, Wr = 0, Pad = 0;
	int Dr = 0, Brk = 0, Seg = 0;
	double V() const { return Hyp(Vx, Vz); }
};

struct FInput { double L = 0, R = 0; bool bUp = false, bDn = false, bDr = false; };

class FSim
{
public:
	FTrack T; IHost* Host = nullptr; FCar E[4]; FInput Key;
	std::vector<FObs> Ob; std::vector<FRampS> Ramp; std::vector<FPadS> Pad; std::vector<FMovS> Mov;
	EPhase Phase = PhMenu; bool bSolo = false; int Diff = 1;
	double Cd = 0, Jump = 9, RaceT = 0, Fin = 0, ObsT = 0, Shake = 0, GoT = 0; int LmI = -1;

	double Rand() { Seed = Seed * 1664525u + 1013904223u; return (Seed >> 8) / 16777216.0; }

	void Load(bool bBack)
	{
		T.Build(bBack);
		Ob.clear(); Ramp.clear(); Pad.clear(); Mov.clear();
		static const double Rr[ObNum] = { .62, .3, .72, .75, .42 };
		auto AddOb = [&](const NRData::FOb& Q) { FObs A; A.T = Q.T; A.S = Q.S; A.X = A.X0 = Q.X; A.Z = A.Z0 = Q.Z; A.H = A.H0 = Q.H; A.Y = A.Y0 = Q.Y; A.R = Rr[Q.T]; A.bHard = Q.T == ObTyre; A.Seg = Q.S; A.So = T.Near(Q.X, Q.Z, Q.S).O; Ob.push_back(A); };
		auto AddRamp = [&](const NRData::FRamp& Q) { Ramp.push_back({ Q.S, Q.X, Q.Z, Q.H, Q.W, Q.L, Q.Hh }); };
		auto AddPad = [&](const NRData::FPad& Q) { Pad.push_back({ Q.S, Q.X, Q.Z, Q.H }); };
		auto AddMov = [&](const NRData::FMov& Q) { const FPos P = T.At(Q.S, 0); FMovS M; M.S = Q.S; M.A = Q.A; M.W = Q.W; M.R = Q.R; M.H = Q.H; M.X = P.X; M.Y = T.HAtS(P.X, P.Z, Q.S); M.Z = P.Z; M.O = 0; M.V = 0; Mov.push_back(M); };
		if (bBack) { for (const auto& Q : NRData::ObBack) AddOb(Q); for (const auto& Q : NRData::RampBack) AddRamp(Q); for (const auto& Q : NRData::PadBack) AddPad(Q); for (const auto& Q : NRData::MovBack) AddMov(Q); }
		else { for (const auto& Q : NRData::ObGo) AddOb(Q); for (const auto& Q : NRData::RampGo) AddRamp(Q); for (const auto& Q : NRData::PadGo) AddPad(Q); for (const auto& Q : NRData::MovGo) AddMov(Q); }
		Home();
	}
	int LmNum() const { return static_cast<int>(sizeof(NRData::LmGo) / sizeof(NRData::LmGo[0])); }
	const NRData::FLm& Lm(int I) const { return T.bBack ? NRData::LmBack[I] : NRData::LmGo[I]; }

	void Home()
	{
		Phase = PhMenu;
		for (int I = 0; I < 4; I++) { FCar& C = E[I]; C = FCar(); C.I = I; C.bMe = I == 0; Put(C, T.START - 6 - I * 5.5, I % 2 ? 2.3 : -2.3); C.S = C.Seg; }
	}
	void Put(FCar& C, double S, double O)
	{
		const FPos P = T.At(S, O); C.Seg = T.Wrap(Rnd(S)); C.X = P.X; C.Z = P.Z; C.H = P.H; C.Y = T.HAtS(P.X, P.Z, C.Seg);
		C.Vx = C.Vz = C.W = 0; C.Dr = 0; C.Be = C.Mini = C.Nt = C.Win = C.St = C.Vy = C.Lvy = 0; C.bAir = false;
	}
	double RampAt(double X, double Z) const
	{
		for (const FRampS& R : Ramp)
		{
			const double Dx = X - R.X, Dz = Z - R.Z; if (Dx * Dx + Dz * Dz > 80) continue;
			const double S = std::sin(R.H), C = std::cos(R.H), F = Dx * S + Dz * C, O = -Dx * C + Dz * S;
			if (F > 0 && F < R.L && std::fabs(O) < R.W / 2) return F / R.L * R.Hh;
		}
		return 0;
	}
	double GAt(double X, double Z, int Hint) const { return T.HAtS(X, Z, Hint) + RampAt(X, Z); }

	void StartRace(bool bInSolo, int InDiff)
	{
		bSolo = bInSolo; Diff = InDiff;
		static const double Dk[3] = { .9, 1, 1.07 }, Ln[4] = { 0, -2.4, 2.2, .3 }, Sk[4] = { 1, 1.0, .965, .93 }; static const int Gr[4] = { 3, 0, 1, 2 };
		for (int I = 0; I < 4; I++)
		{
			FCar& C = E[I]; const int G = Gr[I]; C.bOn = I == 0 || !bSolo;
			Put(C, T.START - 5.8 - G * 5.5, (G % 2 ? 1 : -1) * 2.3);
			C.S = C.Seg; C.Prog = C.Seg - T.START; C.Done = 0; C.N = 0; C.Sl = 0; C.Lane = Ln[I]; C.Sk = Sk[I] * Dk[Diff]; C.Stk = 0; C.Wr = 0; C.Pad = 0; C.bNew = false;
		}
		if (bSolo) { Put(E[0], T.START - 6, 0); E[0].Prog = -6; E[0].S = T.START - 6; }
		RaceT = 0; Fin = 0; Phase = PhCount; Cd = 3.8; Jump = 9; GoT = 0; LmI = -1; Shake = 0;
		for (FObs& O : Ob) Restore(O); for (FMovS& M : Mov) M.St = 0;
	}
	int RankOf(const FCar& C) const
	{
		int R = 1; for (const FCar& Q : E) if (Q.bOn && &Q != &C && (Q.Done > 0 ? !(C.Done > 0) || Q.Done < C.Done : !(C.Done > 0) && Q.Prog > C.Prog)) R++; return R;
	}
	double Progress() const { return Clamp((E[0].S - T.START) / (T.FIN - T.START), 0, 1); }

	void UseN()
	{
		FCar& C = E[0]; if (Phase != PhRace) return; if (C.Win > 0) { MiniB(); return; }
		if (C.N >= 1 && C.Nt < .5) { C.N -= 1; C.Nt = 2.8; C.Win = 0; Host->Pop(PopNitro, 0); Host->Boost(1); Shake = MaxD(Shake, .25); }
	}
	void MiniB() { FCar& C = E[0]; if (C.Win > 0) { C.Win = 0; C.Mini = .75; Host->Pop(PopMini, 0); Host->Boost(.5); } }
	void GasTap() { if (Phase == PhCount) { Jump = Cd; return; } if (Phase == PhRace) MiniB(); }
	void Reset() { if (Phase != PhRace) return; Unstick(E[0]); Host->ResetCamera(); }

	void Step(double Dt)
	{
		FCar& Me = E[0];
		if (Phase == PhCount)
		{
			const double C0 = std::ceil(Cd - .8); Cd -= Dt; const double C1 = std::ceil(Cd - .8);
			if (C1 != C0 && C1 > 0) Host->Beep(420, .14);
			if (Cd <= .8) { Phase = PhRace; GoT = .7; Host->Beep(880, .4); if (std::fabs(Jump - .8) < .5) { Me.Mini = 1.1; Host->Pop(PopStart, 0); Host->Boost(.7); } }
			return;
		}
		if (Phase != PhRace && Phase != PhDone) return;
		RaceT += Dt; if (GoT > 0) GoT -= Dt;
		for (FCar& C : E)
		{
			if (!C.bOn) continue;
			if (C.bMe && Phase == PhRace) Drive(C, Dt, Key.R - Key.L, !Key.bDn && Key.bUp, Key.bDn, Key.bDr);
			else
			{
				if (C.bMe) C.Sk = .8;
				AiStep(C, Dt);
				if (C.V() < 2.5 && !(C.Done > 0) && C.S < T.FIN) { if ((C.Stk += Dt) > 1.6) { C.Stk = 0; Unstick(C); } } else C.Stk = 0;
			}
			if (!(C.Done > 0) && C.S >= T.FIN && C.Prog > T.TN * .5) { C.Done = RaceT; if (C.bMe) { Phase = PhDone; Fin = 0; Host->Boost(.6); Host->Finished(); } }
		}
		StepObs(Dt);
		if (!bSolo) Bump();
		if (Phase == PhRace)
		{
			for (int I = 0; I < LmNum(); I++) if (std::fabs(Lm(I).S - Me.S) < 3 && LmI != I) { LmI = I; Host->Landmark(I); }
		}
		if (Phase == PhDone) { if (std::floor(Fin * 2.2) != std::floor((Fin + Dt) * 2.2)) Firework(); Fin += Dt; }
		if (Phase == PhRace)
		{
			const double H = T.H[Me.Seg];
			if (Me.V() > 6 && std::cos(std::atan2(Me.Vx, Me.Vz) - H) < -.3) { if ((Me.Wr += Dt) > .8) { Me.Wr = -1.5; Host->Toast(ToastWrong); } } else if (Me.Wr > 0) Me.Wr = 0;
			if (Me.V() < 2 && Key.bUp && !Key.bDn) { if ((Me.Stk += Dt) > 2.2) { Reset(); Me.Stk = 0; } } else Me.Stk = 0;
		}
	}

	// 自動駕駛測試用的按鍵
	void BotKeys()
	{
		FCar& C = E[0]; const double V = C.V(), La = 7 + V * .38; const FPos P = T.At(C.S + La, Dodge(C.S, V, T.RL[T.Wrap(Rnd(C.S + La))] * .8, La));
		const double A = std::atan2(P.X - C.X, P.Z - C.Z), Dv = V > 3 ? std::atan2(C.Vx, C.Vz) : C.H, D = AngD(A - Dv); double Kk = 0;
		for (int J = 4; J < 30; J += 3) Kk = MaxD(Kk, std::fabs(T.K[T.Wrap(Rnd(C.S + J))]));
		const double Vt = T.VT[T.Wrap(Rnd(C.S + V * .25))];
		Key.bUp = true; Key.bDn = V > Vt * 1.25 && !C.Dr; Key.L = D > .035 ? 1 : 0; Key.R = D < -.035 ? 1 : 0; Key.bDr = Kk > .04 && V > 15 && std::fabs(D) > .06;
	}

	double Dodge(double S, double V, double Off, double La) const
	{
		for (const FObs& O : Ob) if (O.bHard && !O.St) DodgeOne(S, V, La, O.S, O.So, .8, Off);
		for (const FMovS& M : Mov) { if (M.St) continue; const double D = M.S - S; DodgeOne(S, V, La, M.S, std::sin((ObsT + D / MaxD(V, 8)) * M.W) * M.A, M.R, Off); }
		return Off;
	}

private:
	unsigned Seed = 20261230u;

	static void Restore(FObs& O) { if (O.St) { O.St = 0; O.X = O.X0; O.Y = O.Y0; O.Z = O.Z0; O.H = O.H0; O.A = O.B = O.C = 0; O.Seg = O.S; O.bMoved = true; } }
	void DodgeOne(double S, double, double La, int Os, double C, double Rr, double& Off) const
	{
		const double D = Os - S; if (D < 1 || D > La + 14) return;
		const double R = Rr + 1.6; if (std::fabs(Off - C) >= R) return;
		const double W = T.W[T.Wrap(Os)] - 1.3, A = C - R, B = C + R; Off = A < -W ? B : B > W ? A : std::fabs(A - Off) < std::fabs(B - Off) ? A : B;
	}
	void Unstick(FCar& C)
	{
		const double P0 = C.Prog, S = MaxD(8, C.S - 12); const int I = T.Wrap(Rnd(S)); Put(C, S, Dodge(S, 20, T.RL[I] * .5, 14));
		C.Prog = P0 - 12; C.S = S; C.Seg = I; const FPos P = T.At(S, 0); C.Vx = std::sin(P.H) * 9; C.Vz = std::cos(P.H) * 9;
	}
	void Drive(FCar& C, double Dt, double Steer, bool bGas, bool bBrk, bool bDrift)
	{
		const double V0 = C.V(), Sh = std::sin(C.H), Ch = std::cos(C.H); double F = C.Vx * Sh + C.Vz * Ch;
		C.St += Clamp(Steer - C.St, -Dt * 7, Dt * 7); if (C.Nt > 0) C.Nt -= Dt; if (C.Mini > 0) C.Mini -= Dt; if (C.Win > 0) C.Win -= Dt;
		const double Bo = C.Nt > 0 ? 1 : C.Mini > 0 ? .55 : 0, Vm = 45 + Bo * 15; C.Brk = bBrk && F > .5 ? 1 : 0; double A = 0;
		if (bGas || Bo > 0) A = (V0 < 14 ? 17 : 13) * MaxD(0, 1 - std::pow(V0 / Vm, 3)) + Bo * 13 * MaxD(0, 1 - V0 / (Vm + 2));
		if (V0 > Vm) A -= (V0 - Vm) * 1.3;
		if (!bGas && !(Bo > 0)) A -= 2.5 + V0 * .05;
		if (bBrk) A = F > .5 ? -30 : F > -8 ? -7 : 0;
		A -= (T.HAtS(C.X + Sh * 2, C.Z + Ch * 2, C.Seg) - T.HAtS(C.X - Sh * 2, C.Z - Ch * 2, C.Seg)) / 4 * 5; C.Acc = Lerp(C.Acc, A, Dt * 8);
		double Dv = std::atan2(C.Vx, C.Vz), Be = V0 > 2 && F > -.5 ? AngD(C.H - Dv) : 0; // Be：車頭和行進方向的夾角
		if (!C.Dr && bDrift && std::fabs(Steer) > .25 && V0 > 15) { C.Dr = Steer > 0 ? 1 : -1; C.DrT = 0; }
		double Sp = V0, W;
		if (C.Dr)
		{
			C.DrT += Dt; const double K = Clamp(V0 / 24, .7, 1), Lim = 1 - Smooth(.62, 1.02, -Be * C.Dr); W = -(C.Dr * (bDrift ? 1.0 : .1) + C.St * 1.45) * K; if (W * C.Dr < 0) W *= Lim;
			const double Gr = (bDrift ? 1.75 : 3.6) + (C.Nt > 0 ? .5 : 0); Dv += std::sin(Clamp(Be, -1.4, 1.4)) * Gr * Dt; Sp -= Sp * std::fabs(std::sin(Be)) * (bDrift ? .17 : .1) * Dt;
			C.N = MinD(2, C.N + std::fabs(Be) * V0 * Dt * .021); Be = AngD(C.H - Dv);
			if ((C.DrT > .22 && (std::fabs(Be) < .13 || Be * C.Dr > .1) && !bDrift) || V0 < 9) { if (C.DrT > .5 && V0 > 12) C.Win = .7; C.Dr = 0; }
			Sp += A * Dt * MaxD(.35, std::cos(Be));
		}
		else
		{
			W = -C.St * (V0 < 8 ? V0 / 8 * 1.5 : Lerp(1.5, .92, Clamp((V0 - 8) / 45, 0, 1))) * (F < -.5 ? -1 : 1);
			if (F < -.5 || (bBrk && V0 < 1.2)) { F += A * Dt; C.Vx = Sh * F; C.Vz = Ch * F; C.H += W * Dt; C.W = W; Move(C, Dt); return; }
			Dv += AngD(C.H - Dv) * (1 - std::exp(-Dt * 9)); Sp += A * Dt;
		}
		if (V0 < 2 && A > 0) Dv = C.H;
		Sp = MaxD(0, Sp); if (bBrk && Sp < .6) { C.Vx = -Sh * .6; C.Vz = -Ch * .6; } else { C.Vx = std::sin(Dv) * Sp; C.Vz = std::cos(Dv) * Sp; }
		C.W += ((C.bAir ? W * .35 : W) - C.W) * MinD(1, Dt * 12); C.H += C.W * Dt; C.Be = Be; Move(C, Dt);
	}
	void Move(FCar& C, double Dt)
	{
		C.X += C.Vx * Dt; C.Z += C.Vz * Dt; const FNear R = T.Near(C.X, C.Z, C.Seg); C.Seg = R.I;
		const double Lim = T.W[R.I] - .75 - std::fabs(std::sin(C.Be)) * .5, H = T.H[R.I], Rx = -std::cos(H), Rz = std::sin(H);
		if (std::fabs(R.O) > Lim)
		{
			const double Sd = Sign(R.O), Ex = std::fabs(R.O) - Lim; C.X -= Rx * Sd * Ex; C.Z -= Rz * Sd * Ex; const double Vn = (C.Vx * Rx + C.Vz * Rz) * Sd;
			if (Vn > 0)
			{
				const double V = C.V(), Sc = Vn / MaxD(V, 1); C.Vx -= Rx * Sd * Vn * 1.18; C.Vz -= Rz * Sd * Vn * 1.18; const double K = 1 - MinD(.5, Sc * .55); C.Vx *= K; C.Vz *= K;
				C.H += AngD(H - C.H) * MinD(1, Sc * .9 + Dt * 2); if (Vn > 5) C.Dr = 0;
				if (C.bMe && Vn > 2.5) { Shake = MaxD(Shake, MinD(1, Vn / 16)); Host->Hit(0, Vn); }
				if (Vn > 2) for (int I = 0; I < 6; I++) Host->Puff(C.X + Rx * Sd * .95, C.Y + .55, C.Z + Rz * Sd * .95, C.Vx * .5 + (Rand() - .5) * 5, Rand() * 3.5, C.Vz * .5 + (Rand() - .5) * 5, .09, .35, 1, 1);
			}
		}
		const double G = GAt(C.X, C.Z, C.Seg);
		if (!C.bAir)
		{
			const double Vg = (G - C.Y) / Dt;
			if (C.bHasLg && C.Y - G > .16 && C.Lvy > 2.6) { C.bAir = true; C.At = 0; C.Vy = MinD(9.5, C.Lvy); C.Y += C.Vy * Dt; }
			else { C.Lvy = Clamp(Lerp(C.Lvy, Vg, .25), -9, 10); C.Y = G; }
		}
		else
		{
			C.Vy -= 21 * Dt; C.Y += C.Vy * Dt; C.At += Dt;
			if (C.Y <= G)
			{
				C.Y = G; C.bAir = false; C.Lvy = 0;
				if (C.bMe && C.At > .28) { Shake = MaxD(Shake, .42); Host->Hit(2, C.At); C.N = MinD(2, C.N + MinD(.5, C.At * .42)); Host->Pop(PopAir, C.At); }
				for (int I = 0; I < 8; I++) Host->Puff(C.X + (Rand() - .5) * 2, G + .2, C.Z + (Rand() - .5) * 2, (Rand() - .5) * 5, .8, (Rand() - .5) * 5, .7, .7, .3, 0);
			}
		}
		C.Lg = G; C.bHasLg = true;
		// 兩端不能開出去
		const double Sf = R.I + R.F;
		if ((R.I > T.TN - 6 && Sf > T.TN - 6) || (R.I < 5 && Sf < 5)) { const FPos Q = T.At(R.I > 9 ? T.TN - 6 : 5, R.O); C.X = Q.X; C.Z = Q.Z; C.Vx *= .2; C.Vz *= .2; }
		C.Prog += Sf - C.S; C.S = Sf; C.O = R.O;
	}
	void AiStep(FCar& C, double Dt)
	{
		const double V = C.V(), La = 7 + V * .34; const int I = T.Wrap(Rnd(C.S + La)); double Off = T.RL[I] * .85 + C.Lane * (1 - MinD(1, std::fabs(T.K[I]) * 22));
		for (const FCar& Q : E) if (&Q != &C && Q.bOn) { const double D = Q.Prog - C.Prog; if (D > 0 && D < 12 && std::fabs(Q.O - C.O) < 2.3) Off += (C.O >= Q.O ? 1 : -1) * 2.4; }
		Off = Dodge(C.S, V, Clamp(Off, -T.W[I] + 1.4, T.W[I] - 1.4), La); const FPos P = T.At(C.S + La, Off);
		const double A = AngD(std::atan2(P.X - C.X, P.Z - C.Z) - (V > 2 ? std::atan2(C.Vx, C.Vz) : C.H)), Gap = C.Prog - E[0].Prog, Rb = C.bMe ? 1 : 1 - Clamp(Gap / 260, -.09, .1);
		const double Tv = MinD(T.VT[T.Wrap(Rnd(C.S + V * .12))] * C.Sk * Rb, std::sqrt(2 * 9 * MaxD(0, T.TN - 14 - C.I * 6 - C.S)) + (C.Done > 0 ? 0 : 6));
		// 直接控制行進方向，車頭再甩出角度
		const double W = Clamp(A * 4.2, -2.6, 2.6), Dv = V > 2 ? std::atan2(C.Vx, C.Vz) + W * Dt : C.H, Vmx = 45 * Rb + (C.Nt > 0 ? 13 : 0); if (C.Nt > 0) C.Nt -= Dt;
		double Sp = V; if (V < MinD(Tv, Vmx)) Sp += (15 * MaxD(.05, 1 - std::pow(V / Vmx, 3)) + (C.Nt > 0 ? 10 : 0)) * Dt; else Sp -= 17 * Dt; Sp = MaxD(Sp, 0);
		C.Brk = V > Tv + 1.5 ? 1 : 0; C.Vx = std::sin(Dv) * Sp; C.Vz = std::cos(Dv) * Sp;
		const double K6 = T.K[T.Wrap(Rnd(C.S + 6))], D2 = std::fabs(K6) > .03 && V > 13 ? Sign(K6) * .62 : 0; C.Sl = Lerp(C.Sl, D2, 1 - std::exp(-Dt * 3.4));
		C.H = Dv - C.Sl; C.Be = -C.Sl; C.Dr = std::fabs(C.Sl) > .22 ? static_cast<int>(Sign(C.Sl)) : 0; C.St = Clamp(-W * .5 - C.Sl * 1.2, -1, 1); C.W = W; if (C.Dr) C.N = MinD(2, C.N + .3 * Dt);
		if (C.N >= 1 && C.Nt <= 0 && MinD(T.VT[T.Wrap(Rnd(C.S + 60))], MinD(T.VT[T.Wrap(Rnd(C.S + 30))], T.VT[T.Wrap(Rnd(C.S + 90))])) > 40) { C.N -= 1; C.Nt = 2.2; }
		Move(C, Dt);
	}
	void Bump()
	{
		for (int I = 0; I < 4; I++) for (int J = I + 1; J < 4; J++)
		{
			FCar &A = E[I], &B = E[J]; if (std::fabs(B.X - A.X) > 5 || std::fabs(B.Z - A.Z) > 5) continue;
			for (double P : { -1.1, 1.1 }) for (double Q : { -1.1, 1.1 })
			{
				const double X = B.X + std::sin(B.H) * Q - A.X - std::sin(A.H) * P, Z = B.Z + std::cos(B.H) * Q - A.Z - std::cos(A.H) * P, D = Hyp(X, Z); if (D >= 1.95 || D <= .01) continue;
				const double Ex = (1.95 - D) / 2, Nx = X / D, Nz = Z / D; A.X -= Nx * Ex; A.Z -= Nz * Ex; B.X += Nx * Ex; B.Z += Nz * Ex;
				const double Rv = (B.Vx - A.Vx) * Nx + (B.Vz - A.Vz) * Nz; if (Rv < 0) { const double K = Rv * .55; A.Vx += Nx * K; A.Vz += Nz * K; B.Vx -= Nx * K; B.Vz -= Nz * K; if (A.bMe && Rv < -2) { Shake = MaxD(Shake, .3); Host->Hit(1, -Rv); } }
			}
		}
	}
	void StepObs(double Dt)
	{
		static const double Slow[ObNum] = { .955, .995, .90, .93, .975 };
		ObsT += Dt; for (FMovS& M : Mov)
		{
			if (M.St)
			{
				M.Age += Dt;
				if (M.St == 1)
				{
					M.Vy -= 20 * Dt; M.X += M.Vx * Dt; M.Y += M.Vy * Dt; M.Z += M.Vz * Dt; M.O += M.Sp * Dt; const double G = T.HAtS(M.X, M.Z, M.S);
					if (M.Y < G) { M.Y = G; M.Vy = std::fabs(M.Vy) * .38; if (M.Vy < .8) M.Vy = 0; const double K = std::exp(-Dt * 1.1); M.Vx *= K; M.Vz *= K; M.Sp *= K; }
					if (M.Age > 6) M.St = 2;
				}
				else if (std::fabs(M.S - E[0].S) > 150) M.St = 0;
				continue;
			}
			const double O = std::sin(ObsT * M.W) * M.A; const FPos P = T.At(M.S, O); M.V = (O - M.O) / Dt; M.O = O; M.X = P.X; M.Z = P.Z; M.Y = T.HAtS(P.X, P.Z, M.S); }
		for (FCar& C : E)
		{
			if (!C.bOn) continue; const double Sh = std::sin(C.H), Ch = std::cos(C.H), V = C.V();
			for (FObs& O : Ob)
			{
				if (O.St == 2 || std::fabs(O.S - C.S) > 9 || (O.St == 1 && O.Age > .25)) continue;
				for (double Q : { 1.25, -1.2 })
				{
					const double X = O.X - C.X - Sh * Q, Z = O.Z - C.Z - Ch * Q, D = Hyp(X, Z), R = O.R + .92; if (D > R || C.Y > O.Y + 1.1) continue; const double Dd = D > 0 ? D : 1;
					if (V > 1.5 && !O.St)
					{
						O.St = 1; O.Age = 0; O.Vx = C.Vx * (.75 + Rand() * .5) + X / Dd * 3; O.Vz = C.Vz * (.75 + Rand() * .5) + Z / Dd * 3; O.Vy = O.bHard ? 1.6 + V * .07 + Rand() * 2 : 2.5 + V * .09 + Rand() * 3; O.Rx = (Rand() - .5) * 16; O.Ry = (Rand() - .5) * 12; O.Rz = (Rand() - .5) * 16; O.A = O.B = O.C = 0;
						C.Vx *= Slow[O.T]; C.Vz *= Slow[O.T]; if (C.bMe) { Shake = MaxD(Shake, .16); Host->HitObs(O.T, V); C.N = MinD(2, C.N + .025); }
						if (O.T != ObCone) for (int I = 0; I < 5; I++) Host->Puff(O.X, O.Y + .5, O.Z, O.Vx * .3 + (Rand() - .5) * 5, Rand() * 3, O.Vz * .3 + (Rand() - .5) * 5, .5, .7, .35, 0);
					}
				}
			}
			for (FMovS& M : Mov)
			{
				if (M.St || std::fabs(M.S - C.S) > 8) continue;
				for (double Q : { 1.25, -1.2 })
				{
					const double X = M.X - C.X - Sh * Q, Z = M.Z - C.Z - Ch * Q, D = Hyp(X, Z), R = M.R + .95; if (D >= R || C.Y >= M.Y + M.R * 1.7) continue;
					if (V < 1.5) continue;
					const double Dd = D > 0 ? D : 1; M.St = 1; M.Age = 0; M.Vx = C.Vx * (.85 + Rand() * .3) + X / Dd * 3; M.Vz = C.Vz * (.85 + Rand() * .3) + Z / Dd * 3; M.Vy = 3 + V * .10; M.Sp = -std::cos(M.H) * M.Vx + std::sin(M.H) * M.Vz;
					C.Vx *= .86; C.Vz *= .86; for (int I = 0; I < 6; I++) Host->Puff(M.X, M.Y + .6, M.Z, M.Vx * .3 + (Rand() - .5) * 6, Rand() * 3, M.Vz * .3 + (Rand() - .5) * 6, .6, .8, .35, 0);
					if (C.bMe) { Shake = MaxD(Shake, .5); Host->Drum(MinD(1, V / 25)); C.N = MinD(2, C.N + .06); }
					break;
				}
			}
			for (const FPadS& P : Pad) if (std::fabs(P.S - C.S) < 3)
			{
				const double Dx = C.X - P.X, Dz = C.Z - P.Z, F = Dx * std::sin(P.H) + Dz * std::cos(P.H), O = -Dx * std::cos(P.H) + Dz * std::sin(P.H);
				if (std::fabs(F) < 2.4 && std::fabs(O) < 2.1 && !(C.Pad > ObsT)) { C.Pad = ObsT + 1; C.Mini = MaxD(C.Mini, 1.15); if (C.bMe) { Host->Pop(PopPad, 0); Host->Boost(.7); } }
			}
		}
		for (FObs& O : Ob)
		{
			if (O.St == 1)
			{
				O.bMoved = true; O.Age += Dt; O.Vy -= 20 * Dt; O.X += O.Vx * Dt; O.Y += O.Vy * Dt; O.Z += O.Vz * Dt; const double G = T.HAt(O.X, O.Z, O.Seg) + .05;
				if (O.Y < G) { O.Y = G; O.Vy = std::fabs(O.Vy) * .35; O.Vx *= .6; O.Vz *= .6; O.Rx *= .55; O.Ry *= .55; O.Rz *= .55; }
				O.A += O.Rx * Dt; O.B += O.Ry * Dt; O.C += O.Rz * Dt; if (O.Age > 5) O.St = 2;
			}
			else if (O.St == 2 && std::fabs(O.S - E[0].S) > 150) Restore(O);
		}
	}
	void Firework()
	{
		const FCar& C = E[0]; const double A = Rand() * 6.2831853, R = 30 + Rand() * 30, X = C.X + std::sin(C.H) * 45 + std::cos(A) * R, Z = C.Z + std::cos(C.H) * 45 + std::sin(A) * R, Y = C.Y + 24 + Rand() * 18, Hu = Rand();
		for (int I = 0; I < 42; I++) { const double U = Rand() * 2 - 1, B = Rand() * 6.2831853, K = std::sqrt(1 - U * U), V = 13 + Rand() * 4; Host->Puff(X, Y, Z, std::cos(B) * K * V, U * V, std::sin(B) * K * V, 1.1, 1.3 + Rand() * .6, 1, 2 + Hu * .999); }
		Host->Thud(.35);
	}
};
}
