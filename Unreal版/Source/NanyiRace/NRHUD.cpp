#include "NRHUD.h"

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "NRPawn.h"
#include "NRSim.h"
#include "Styling/CoreStyle.h"

namespace NRHUDDetail
{
	const FLinearColor Ink(0.012f, 0.014f, 0.017f, 0.72f);
	const FLinearColor Paper(0.93f, 0.91f, 0.86f, 1.f);
	const FLinearColor Dim(0.62f, 0.62f, 0.60f, 1.f);
	const FLinearColor Red(0.50f, 0.035f, 0.02f, 0.96f);
	const FLinearColor Gold(1.f, 0.42f, 0.02f, 1.f);
	const FLinearColor Blue(0.10f, 0.42f, 1.f, 1.f);

	FString Clock(double Seconds)
	{
		const int32 Minutes = static_cast<int32>(Seconds / 60.0);
		const double Rest = Seconds - Minutes * 60.0;
		return FString::Printf(TEXT("%d:%05.2f"), Minutes, Rest);
	}

	const TCHAR* DriverName(int32 Index)
	{
		static const TCHAR* Names[4] = { TEXT("你"), TEXT("藍隼"), TEXT("金烏"), TEXT("白鷺") };
		return Names[FMath::Clamp(Index, 0, 3)];
	}

	FLinearColor Fade(const FLinearColor& Color, float Alpha)
	{
		return FLinearColor(Color.R, Color.G, Color.B, Color.A * FMath::Clamp(Alpha, 0.f, 1.f));
	}
}

int32 ANRHUD::RowAt(float X, float Y) const
{
	for (int32 Index = 0; Index < RowBoxes.Num(); ++Index)
	{
		const FVector4& Box = RowBoxes[Index];
		if (X >= Box.X && X <= Box.X + Box.Z && Y >= Box.Y && Y <= Box.Y + Box.W)
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

void ANRHUD::Write(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, bool bCenter, bool bHeavy)
{
	if (Text.IsEmpty() || Color.A <= 0.01f)
	{
		return;
	}
	// 沒有 UFont 時 Canvas 會直接不畫字，所以先給 Roboto，再換成有中文字的 Slate 字型
	const UFont* Font = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
	if (!Font)
	{
		return;
	}
	FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Text), Font, Color);
	Item.SlateFontInfo = FCoreStyle::GetDefaultFontStyle(FName(bHeavy ? TEXT("Bold") : TEXT("Regular")), FMath::Max(6.f, FMath::RoundToFloat(Size * Unit)));
	Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.6f * Color.A), FVector2D(1.5, 1.5) * Unit);
	Item.bCentreX = bCenter;
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void ANRHUD::DrawHUD()
{
	Super::DrawHUD();
	const ANRPawn* Pawn = Cast<ANRPawn>(GetOwningPawn());
	if (!Canvas || !Pawn || !Pawn->GetSim())
	{
		return;
	}
	using namespace NRHUDDetail;
	Unit = FMath::Max(0.45f, Canvas->ClipY / 1080.f);
	RowBoxes.Reset();
	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;
	const float U = Unit;

	switch (Pawn->GetScreen())
	{
	case ENRScreen::Menu:
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.42f), 0.f, 0.f, (Pawn->IsTouch() ? 1330.f : 760.f) * U, H);
		Write(TEXT("南藝賽車大賽"), 84.f * U, 120.f * U, 50.f, Paper);
		DrawRect(Red, 90.f * U, 214.f * U, 120.f * U, 6.f * U);
		DrawRows(*Pawn, 84.f * U, 270.f * U, 580.f * U);
		Write(Pawn->IsTouch() ? TEXT("點一下切換") : TEXT("↑↓ 選擇　←→ 切換　Enter 確定　滑鼠和手把也可以"), 88.f * U, H - 96.f * U, 13.f, Dim, false, false);
		Write(TEXT("地圖 © OpenStreetMap 貢獻者　汽車模型 Car Concept，Eric Chadwick／DGG，CC BY 4.0　非校方官方作品"), 88.f * U, H - 62.f * U, 10.f, Dim, false, false);
		break;
	case ENRScreen::Race:
		DrawRace(*Pawn);
		break;
	case ENRScreen::Pause:
		DrawRace(*Pawn);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), 0.f, 0.f, W, H);
		Write(TEXT("暫停"), W * 0.5f, 210.f * U, 42.f, Paper, true);
		DrawRows(*Pawn, W * 0.5f - 280.f * U, 330.f * U, 560.f * U);
		if (Pawn->IsTouch())
		{
			Write(TEXT("自動加油門。過彎按方向加甩尾，甩完放開方向再點一下甩尾有小噴"), W * 0.5f, H - 200.f * U, 16.f, Paper, true, false);
			break;
		}
		Write(TEXT("↑ 油門　↓ 煞車　←→ 轉彎　Shift 甩尾　空白鍵 氮氣"), W * 0.5f, H - 250.f * U, 15.f, Paper, true, false);
		Write(TEXT("甩完尾馬上再按一次 ↑ 有小噴　C 視角　R 回賽道　F3 顯示幀數"), W * 0.5f, H - 215.f * U, 15.f, Paper, true, false);
		Write(TEXT("手把：RT 油門　LT 煞車　RB 甩尾　A 氮氣　X 回賽道　Y 視角"), W * 0.5f, H - 180.f * U, 15.f, Dim, true, false);
		break;
	default:
		DrawResult(*Pawn);
		break;
	}
	if (Pawn->ShowFps())
	{
		Write(FString::Printf(TEXT("%d FPS"), FMath::RoundToInt32(Pawn->GetFps())), W * 0.5f, 8.f * U, 13.f, Paper, true);
	}
}

void ANRHUD::DrawRows(const ANRPawn& Pawn, float X, float Y, float Width)
{
	using namespace NRHUDDetail;
	const float U = Unit;
	const TArray<FNRRow>& Rows = Pawn.GetRows();
	// 觸控用兩欄、每列高一點，手指才按得準
	const bool bTouch = Pawn.IsTouch();
	const float High = (bTouch ? 112.f : 66.f) * U;
	const float Gap = (bTouch ? 14.f : 8.f) * U;
	const int32 Tall = bTouch ? (Rows.Num() + 1) / 2 : Rows.Num();
	if (bTouch && Pawn.GetScreen() != ENRScreen::Menu)
	{
		X = (Canvas->ClipX - Width * 2.f - Gap) * 0.5f;
	}
	for (int32 Index = 0; Index < Rows.Num(); ++Index)
	{
		const bool bPick = Index == Pawn.GetSelected();
		const float Top = Y + (Index % Tall) * (High + Gap);
		const float Side = X + (Index / Tall) * (Width + Gap);
		const float Pad = (High - 66.f * U) * 0.5f;
		DrawRect(bPick && !bTouch ? Red : bTouch && Index == 0 ? Red : Ink, Side, Top, Width, High);
		RowBoxes.Add(FVector4(Side, Top, Width, High));
		Write(Rows[Index].Label, Side + 24.f * U, Top + Pad + 16.f * U, 20.f, Paper);
		if (!Rows[Index].Value.IsEmpty())
		{
			Write(FString::Printf(TEXT("‹  %s  ›"), *Rows[Index].Value), Side + Width * 0.66f, Top + Pad + 17.f * U, 19.f, bPick || bTouch ? Paper : Dim, true);
		}
	}
}

void ANRHUD::DrawRace(const ANRPawn& Pawn)
{
	using namespace NRHUDDetail;
	const NRSim::FSim& Sim = *Pawn.GetSim();
	const NRSim::FCar& Car = Sim.E[0];
	const float U = Unit;
	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;

	// 左上：名次、進度、時間
	if (!Sim.bSolo)
	{
		Write(FString::FromInt(Sim.RankOf(Car)), 56.f * U, 26.f * U, 62.f, Paper);
		Write(TEXT("/4"), 118.f * U, 84.f * U, 24.f, Dim);
	}
	const float Left = Sim.bSolo ? 56.f * U : 190.f * U;
	Write(Clock(Sim.RaceT), Left, 42.f * U, 24.f, Paper);
	const float Done = static_cast<float>(Sim.Progress());
	Write(FString::Printf(TEXT("進度 %d%%"), FMath::RoundToInt32(Done * 100.f)), Left, 86.f * U, 14.f, Paper, false, false);
	DrawRect(Ink, Left, 118.f * U, 220.f * U, 6.f * U);
	DrawRect(Gold, Left, 118.f * U, 220.f * U * Done, 6.f * U);

	DrawMap(Pawn);

	// 右下：速度、氮氣
	const int32 Speed = FMath::RoundToInt32(Car.V() * 3.6 * 1.25);
	const bool bTouch = Pawn.IsTouch();
	const float SpeedX = bTouch ? W * 0.5f : W - 210.f * U;
	Write(FString::FromInt(Speed), SpeedX, H - 230.f * U, 74.f, Paper, true);
	Write(TEXT("km/h"), SpeedX + 122.f * U, H - 140.f * U, 16.f, Dim, true);
	const float BarX = bTouch ? W * 0.5f - 150.f * U : W - 360.f * U;
	const float BarY = H - 92.f * U;
	const float BarW = 300.f * U;
	for (int32 Can = 0; Can < 2; ++Can)
	{
		const float X = BarX + Can * (BarW + 8.f * U) * 0.5f;
		const float Wide = BarW * 0.5f - 4.f * U;
		const float Fill = Car.Nt > 0.0 ? (Can == 0 ? static_cast<float>(FMath::Min(1.0, Car.Nt / 2.8)) : 0.f) : static_cast<float>(FMath::Clamp(Car.N - Can, 0.0, 1.0));
		DrawRect(Ink, X, BarY, Wide, 18.f * U);
		DrawRect(Car.Nt > 0.0 ? Blue : Fill >= 1.f ? Gold : FLinearColor(0.75f, 0.30f, 0.05f, 1.f), X, BarY, Wide * Fill, 18.f * U);
	}
	const FString Hint = Sim.Phase == NRSim::PhCount ? (bTouch ? TEXT("倒數到 0 的瞬間按氮氣，有完美起步") : TEXT("倒數到 0 的瞬間按 ↑，有完美起步")) : Car.Win > 0.0 ? (bTouch ? TEXT("放開方向，再點甩尾　小噴") : TEXT("再按一次 ↑ 小噴")) : Car.N >= 1.0 && Car.Nt <= 0.0 && !bTouch ? TEXT("空白鍵　氮氣") : TEXT("");
	Write(Hint, BarX + BarW * 0.5f, H - 62.f * U, 14.f, Car.Win > 0.0 ? Gold : Paper, true);

	// 觸控按鈕
	if (bTouch && !Pawn.IsShooting())
	{
		for (int32 Index = 0; Index < static_cast<int32>(ENRPad::Num); ++Index)
		{
			const FNRPad Pad = ANRPawn::GetPad(Index, W, H);
			const bool bDown = Pawn.IsPadDown(Index);
			const bool bReady = Index == static_cast<int32>(ENRPad::Nitro) && Car.N >= 1.0 && Car.Nt <= 0.0;
			const FLinearColor Fill = bDown ? FLinearColor(1.f, 1.f, 1.f, 0.38f) : bReady ? FLinearColor(0.75f, 0.30f, 0.05f, 0.62f) : FLinearColor(0.f, 0.f, 0.f, 0.34f);
			FCanvasNGonItem Disc(Pad.Center, FVector2D(Pad.Radius, Pad.Radius), 36, Fill);
			Disc.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Disc);
			const float Size = Pad.Radius / U * 0.30f;
			Write(Pad.Label, static_cast<float>(Pad.Center.X), static_cast<float>(Pad.Center.Y) - Size * U * 0.92f, Size, Paper, true);
		}
	}

	// 中間：甩尾角度、提示、景點、倒數
	if (Car.Dr && Car.DrT > 0.25 && Sim.Phase == NRSim::PhRace)
	{
		Write(FString::Printf(TEXT("甩尾 %d°"), FMath::RoundToInt32(FMath::Abs(Car.Be) * 57.3)), W * 0.5f, H - 210.f * U, 24.f, Paper, true);
	}
	Write(Pawn.GetPopText(), W * 0.5f, H * 0.30f, 34.f, Fade(Gold, Pawn.GetPopLeft() * 3.f), true);
	Write(Pawn.GetToastText(), W * 0.5f, H * 0.40f, 24.f, Fade(Paper, Pawn.GetToastLeft() * 3.f), true);
	Write(Pawn.GetLandmarkText(), W * 0.5f, 120.f * U, 38.f, Fade(Paper, Pawn.GetLandmarkLeft() * 1.5f), true);
	if (Sim.Phase == NRSim::PhCount)
	{
		const int32 Count = FMath::CeilToInt32(Sim.Cd - 0.8);
		if (Count > 0 && Count < 4)
		{
			Write(FString::FromInt(Count), W * 0.5f, H * 0.24f, 130.f, Paper, true);
		}
	}
	else if (Sim.GoT > 0.0 && Sim.Phase == NRSim::PhRace)
	{
		Write(TEXT("出發"), W * 0.5f, H * 0.26f, 96.f, Gold, true);
	}
	if (Sim.Phase == NRSim::PhDone)
	{
		Write(TEXT("終　點"), W * 0.5f, H * 0.20f, 84.f, Paper, true);
	}
}

void ANRHUD::DrawMap(const ANRPawn& Pawn)
{
	using namespace NRHUDDetail;
	const NRSim::FSim& Sim = *Pawn.GetSim();
	const int32 Dir = Sim.T.bBack ? 1 : 0;
	const int32 Total = NRSim::FTrack::TN;
	if (MapDir != Dir || MapPoints.Num() == 0)
	{
		MapDir = Dir;
		MapPoints.Reset();
		FVector2D Low(1e9, 1e9);
		FVector2D High(-1e9, -1e9);
		for (int32 Index = 0; Index < Total; Index += 12)
		{
			const FVector2D Point(Sim.T.X[Index], Sim.T.Z[Index]);
			MapPoints.Add(Point);
			Low.X = FMath::Min(Low.X, Point.X);
			Low.Y = FMath::Min(Low.Y, Point.Y);
			High.X = FMath::Max(High.X, Point.X);
			High.Y = FMath::Max(High.Y, Point.Y);
		}
		MapScale = 1.0 / FMath::Max(High.X - Low.X, High.Y - Low.Y);
		MapMin = Low;
	}
	const float U = Unit;
	const double Size = 270.0 * U;
	const FVector2D Corner(Canvas->ClipX - 230.0 * U, 34.0 * U);
	auto Place = [&](double X, double Z)
	{
		return Corner + (FVector2D(X, Z) - MapMin) * MapScale * Size;
	};
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (int32 Index = 1; Index < MapPoints.Num(); ++Index)
		{
			const FVector2D A = Place(MapPoints[Index - 1].X, MapPoints[Index - 1].Y);
			const FVector2D B = Place(MapPoints[Index].X, MapPoints[Index].Y);
			DrawLine(static_cast<float>(A.X), static_cast<float>(A.Y), static_cast<float>(B.X), static_cast<float>(B.Y), Pass == 0 ? FLinearColor(0.f, 0.f, 0.f, 0.6f) : Paper, (Pass == 0 ? 9.f : 4.f) * U);
		}
	}
	const FVector2D Goal = Place(Sim.T.X[NRSim::FTrack::FIN], Sim.T.Z[NRSim::FTrack::FIN]);
	DrawRect(Red, static_cast<float>(Goal.X) - 6.f * U, static_cast<float>(Goal.Y) - 6.f * U, 12.f * U, 12.f * U);
	for (int32 Index = 3; Index >= 0; --Index)
	{
		const NRSim::FCar& Car = Sim.E[Index];
		if (!Car.bOn)
		{
			continue;
		}
		const FVector2D Spot = Place(Car.X, Car.Z);
		const float Half = (Index == 0 ? 8.f : 6.f) * U;
		DrawRect(FLinearColor::White, static_cast<float>(Spot.X) - Half - 2.f * U, static_cast<float>(Spot.Y) - Half - 2.f * U, (Half + 2.f * U) * 2.f, (Half + 2.f * U) * 2.f);
		DrawRect(ANRPawn::CarColor(Index), static_cast<float>(Spot.X) - Half, static_cast<float>(Spot.Y) - Half, Half * 2.f, Half * 2.f);
	}
}

void ANRHUD::DrawResult(const ANRPawn& Pawn)
{
	using namespace NRHUDDetail;
	const NRSim::FSim& Sim = *Pawn.GetSim();
	const float U = Unit;
	const float W = Canvas->ClipX;
	const float X = W * 0.5f - 330.f * U;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.62f), X - 40.f * U, 110.f * U, 740.f * U, 800.f * U);
	const NRSim::FCar& Me = Sim.E[0];
	Write(Sim.bSolo ? Clock(Me.Done) : FString::Printf(TEXT("第 %d 名"), Sim.RankOf(Me)), W * 0.5f, 140.f * U, 54.f, Paper, true);
	float Y = 262.f * U;
	for (int32 Rank = 1; Rank <= 4; ++Rank)
	{
		for (int32 Index = 0; Index < 4; ++Index)
		{
			const NRSim::FCar& Car = Sim.E[Index];
			if (!Car.bOn || Sim.RankOf(Car) != Rank)
			{
				continue;
			}
			DrawRect(Index == 0 ? FLinearColor(0.35f, 0.03f, 0.02f, 0.8f) : Ink, X, Y, 660.f * U, 62.f * U);
			Write(FString::FromInt(Rank), X + 22.f * U, Y + 14.f * U, 21.f, Paper);
			DrawRect(ANRPawn::CarColor(Index), X + 74.f * U, Y + 20.f * U, 22.f * U, 22.f * U);
			Write(DriverName(Index), X + 120.f * U, Y + 14.f * U, 21.f, Paper);
			Write(Car.Done > 0.0 ? Clock(Car.Done) : FString(TEXT("還在跑")), X + 480.f * U, Y + 14.f * U, 21.f, Paper);
			Y += 70.f * U;
		}
	}
	Write(FString(Pawn.IsNewBest() ? TEXT("新紀錄　") : TEXT("最佳紀錄　")) + Clock(Pawn.GetBest()), W * 0.5f, Y + 14.f * U, 20.f, Pawn.IsNewBest() ? Gold : Dim, true);
	DrawRows(Pawn, X, 700.f * U, 660.f * U);
}
