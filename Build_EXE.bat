@echo off
chcp 65001 >nul
title Build Smart Task Dashboard EXE
color 0B

echo.
echo  ================================================
echo   Building Standalone EXE with PyInstaller
echo  ================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.8+ first.
    pause
    exit /b 1
)

:: Install pyinstaller if needed
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] Failed to install PyInstaller.
        pause
        exit /b 1
    )
)

set "SCRIPT_DIR=%~dp0"
set "SRC=%SCRIPT_DIR%..\src\task_dashboard.py"
set "DIST=%SCRIPT_DIR%dist"
set "BUILD=%SCRIPT_DIR%build"

if not exist "%SRC%" (
    echo [ERROR] Source file not found: %SRC%
    pause
    exit /b 1
)

echo Source : %SRC%
echo Output : %DIST%\SmartTaskDashboard.exe
echo.

:: Clean previous
if exist "%DIST%" rd /s /q "%DIST%"
if exist "%BUILD%" rd /s /q "%BUILD%"
if exist "%SCRIPT_DIR%SmartTaskDashboard.spec" del /f /q "%SCRIPT_DIR%SmartTaskDashboard.spec"

echo Building... (මෙය මිනිත්තු කිහිපයක් ගත විය හැක)
echo.

python -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name "SmartTaskDashboard" ^
    --distpath "%DIST%" ^
    --workpath "%BUILD%" ^
    --specpath "%SCRIPT_DIR%" ^
    --clean ^
    "%SRC%"

if errorlevel 1 (
    echo.
    echo [ERROR] Build failed.
    pause
    exit /b 1
)

echo.
echo  ================================================
echo   Build Successful!
echo  ================================================
echo.
echo  EXE ගොනුව: %DIST%\SmartTaskDashboard.exe
echo.
echo  මෙම .exe ගොනුව ඕනෑම Windows පරිගණකයකට
echo  copy කර double-click කර run කළ හැක.
echo  (Python අවශ්‍ය නැත)
echo.
echo  දත්ත තවමත් %%APPDATA%%\SmartTaskDashboard\ තුළ සුරැකේ.
echo.
pause

:: Open dist folder
explorer "%DIST%"
