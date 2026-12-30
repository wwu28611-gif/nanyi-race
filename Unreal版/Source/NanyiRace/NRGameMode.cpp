#include "NRGameMode.h"

#include "NRHUD.h"
#include "NRPawn.h"

ANRGameMode::ANRGameMode()
{
	DefaultPawnClass = ANRPawn::StaticClass();
	HUDClass = ANRHUD::StaticClass();
}
