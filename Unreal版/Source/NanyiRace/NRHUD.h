#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "NRHUD.generated.h"

class ANRPawn;

// 比賽畫面、選單、結果，全部直接畫在畫布上
UCLASS()
class NANYIRACE_API ANRHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;
	int32 RowAt(float X, float Y) const; // 滑鼠指到第幾列，沒有就是 INDEX_NONE

private:
	void Write(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, bool bCenter = false, bool bHeavy = true);
	void DrawRace(const ANRPawn& Pawn);
	void DrawMap(const ANRPawn& Pawn);
	void DrawRows(const ANRPawn& Pawn, float X, float Y, float Width);
	void DrawResult(const ANRPawn& Pawn);

	float Unit = 1.f; // 以 1080 高為基準
	TArray<FVector4> RowBoxes;
	TArray<FVector2D> MapPoints;
	int32 MapDir = -1;
	FVector2D MapMin = FVector2D::ZeroVector;
	double MapScale = 1.0;
};
