@echo off
chcp 65001 >nul
title Smart Task Dashboard - Make Setup.exe
color 0E
cd /d "%~dp0"

echo.
echo  ==== Step 1/2: EXE සාදමින් ====
call "%~dp0Build_EXE.bat"
if not exist "%~dp0dist\SmartTaskDashboard.exe" (
    echo [ERROR] EXE සෑදී නැත. Build_EXE.bat දෝෂය බලන්න.
    pause
    exit /b 1
)

echo.
echo  ==== Step 2/2: Setup.exe සාදමින් ====
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" (
    echo [ERROR] Inno Setup 6 හමු නොවීය.
    echo https://jrsoftware.org/isdl.php වෙතින් install කර නැවත run කරන්න.
    pause
    exit /b 1
)

"%ISCC%" "%~dp0SmartTaskDashboard.iss"
if errorlevel 1 (
    echo [ERROR] Setup compile අසාර්ථකයි.
    pause
    exit /b 1
)

echo.
echo  ================================================
echo   Setup.exe සාදා ඇත: installer\output\
echo   SmartTaskDashboard_Setup_1.0.0.exe
echo  ================================================
echo  මෙම Setup.exe එක ඕනෑම Windows පරිගණකයකට copy කර
echo  double-click කර install කළ හැක (Python අවශ්‍ය නැත).
echo.
explorer "%~dp0output"
pause
