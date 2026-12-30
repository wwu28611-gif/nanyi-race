@echo off
chcp 65001 >nul
if not exist "%~dp0Content\Race\Maps\Race.umap" (
  echo.
  echo   校園還沒匯入，請先點 build.bat，等它跑完再玩
  echo.
  pause
  exit /b 1
)
start "" "D:\UE5Projects\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0NanyiRace.uproject" /Game/Race/Maps/Race -game -nosplash -fullscreen -ResX=1920 -ResY=1080
