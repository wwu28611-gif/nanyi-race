@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"
title 南藝賽車大賽 打包安卓 APK 請不要關
set "UE=D:\UE5Projects\UE_5.8"
set "ED=%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
set "PRJ=%~dp0NanyiRace.uproject"
set "OUT=%~dp0Saved\NA"
if not exist "%OUT%" mkdir "%OUT%"
del /q "%OUT%\apk_*.log" 2>nul
echo.
echo   把 Unreal 版打包成安卓 APK，這個視窗不要關，也不要開 Unreal
echo.
if not exist "%~dp0Content\Race\Maps\Race.umap" (echo   校園還沒匯入，請先跑完 build.bat & pause & exit /b 1)
echo   [1/4] 檢查安卓工具
if not exist "%UE%\Engine\Source\Runtime\Launch\Public\Android" if not exist "%UE%\Engine\Platforms\Android" if not exist "%UE%\Engine\Build\Android" (
  echo NO_ANDROID_PART>"%OUT%\status.txt"
  echo.
  echo   你的 Unreal 5.8 還沒裝安卓元件。到 Epic Games Launcher：
  echo   Unreal Engine - Library - 5.8 - Launch 旁邊的小箭頭 - Options - 勾 Android - Apply
  echo   裝好再點一次這個檔案
  pause & exit /b 1
)
echo SDK>"%OUT%\status.txt"
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" Turnkey -command=VerifySdk -platform=Android -UpdateIfNeeded -noturnkeyvariables -utf8output >"%OUT%\apk_sdk.log" 2>&1
if errorlevel 1 (
  echo SDK_FAILED>"%OUT%\status.txt"
  echo   安卓開發工具還沒裝好。照「APK-README.txt」做，或把 Saved\NA\apk_sdk.log 傳給 Claude
  pause & exit /b 1
)
echo   [2/4] 編譯編輯器程式
echo COMPILE>"%OUT%\status.txt"
call "%UE%\Engine\Build\BatchFiles\Build.bat" NanyiRaceEditor Win64 Development -Project="%PRJ%" -WaitMutex >"%OUT%\apk_compile.log" 2>&1
if errorlevel 1 (echo COMPILE_FAILED>"%OUT%\status.txt" & echo   編譯失敗，把 Saved\NA\apk_compile.log 傳給 Claude & pause & exit /b 1)
echo   [3/4] 做手機用的地圖
echo PHONE_MAP>"%OUT%\status.txt"
set "NRSTAGE=phone"
"%ED%" "%PRJ%" -ExecutePythonScript="%~dp0Tools\race_level.py" -RenderOffscreen -unattended -nopause -nosplash -log -abslog="%OUT%\apk_map.log" >nul 2>&1
set "NRSTAGE="
if not exist "%~dp0Content\Race\Maps\RaceM.umap" (echo PHONE_MAP_FAILED>"%OUT%\status.txt" & echo   手機地圖沒做成，把 Saved\NA\apk_map.log 傳給 Claude & pause & exit /b 1)
echo   [4/4] 打包，第一次要很久
echo PACKAGE>"%OUT%\status.txt"
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%PRJ%" -noP4 -platform=Android -cookflavor=ASTC -clientconfig=Shipping -map=/Game/Race/Maps/RaceM -build -cook -stage -pak -iostore -compressed -package -archive -archivedirectory="%~dp0成品" -utf8output >"%OUT%\apk_package.log" 2>&1
if errorlevel 1 (echo PACKAGE_FAILED>"%OUT%\status.txt" & echo   打包失敗，把 Saved\NA\apk_package.log 傳給 Claude & pause & exit /b 1)
echo APK_DONE>"%OUT%\status.txt"
echo.
echo   完成！APK 在「成品」資料夾裡的 Android_ASTC，傳到手機點開就能裝
explorer "%~dp0成品"
pause
exit /b 0
