@echo off
chcp 65001 >nul
title Smart Task Dashboard - Installer
color 0A

echo.
echo  ================================================
echo   Smart Daily ^& Future Task Dashboard - Installer
echo   කාර්යාල දෛනික සහ අනාගත කාර්ය Dashboard
echo  ================================================
echo.

:: Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python හමු නොවීය!
    echo.
    echo කරුණාකර Python 3.8+ ස්ථාපනය කරන්න:
    echo https://www.python.org/downloads/
    echo.
    echo Install කිරීමේදී "Add Python to PATH" tick කරන්න.
    echo.
    pause
    exit /b 1
)

echo [OK] Python හමු විය.
python --version
echo.

set "INSTALL_DIR=%LOCALAPPDATA%\SmartTaskDashboard"
set "SCRIPT_DIR=%~dp0"
set "SRC=%SCRIPT_DIR%..\src\task_dashboard.py"

if not exist "%SRC%" (
    echo [ERROR] task_dashboard.py හමු නොවීය.
    echo මෙම Install.bat ගොනුව installer ෆෝල්ඩරය තුළ තිබිය යුතුය.
    pause
    exit /b 1
)

echo Install directory: %INSTALL_DIR%
echo.

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

echo Copying program files...
copy /Y "%SRC%" "%INSTALL_DIR%\task_dashboard.py" >nul
if errorlevel 1 (
    echo [ERROR] Copy failed. Run as Administrator උත්සාහ කරන්න.
    pause
    exit /b 1
)

:: Create launcher
(
echo @echo off
echo cd /d "%%~dp0"
echo start "" pythonw "%%~dp0task_dashboard.py"
) > "%INSTALL_DIR%\SmartTaskDashboard.bat"

:: Create VBS silent launcher (no console window)
(
echo Set WshShell = CreateObject^("WScript.Shell"^)
echo WshShell.Run chr^(34^) ^& "%INSTALL_DIR%\task_dashboard.py" ^& chr^(34^), 0
echo Set WshShell = Nothing
) > "%INSTALL_DIR%\launch.vbs"

:: Desktop shortcut
set "DESKTOP=%USERPROFILE%\Desktop"
set "SHORTCUT=%DESKTOP%\Smart Task Dashboard.lnk"

echo Creating Desktop shortcut...
powershell -NoProfile -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $s = $ws.CreateShortcut('%SHORTCUT%'); ^
   $s.TargetPath = 'pythonw.exe'; ^
   $s.Arguments = '\"%INSTALL_DIR%\task_dashboard.py\"'; ^
   $s.WorkingDirectory = '%INSTALL_DIR%'; ^
   $s.Description = 'Smart Daily & Future Task Dashboard'; ^
   $s.Save()"

:: Start Menu
set "STARTMENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Smart Task Dashboard"
if not exist "%STARTMENU%" mkdir "%STARTMENU%"

powershell -NoProfile -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $s = $ws.CreateShortcut('%STARTMENU%\Smart Task Dashboard.lnk'); ^
   $s.TargetPath = 'pythonw.exe'; ^
   $s.Arguments = '\"%INSTALL_DIR%\task_dashboard.py\"'; ^
   $s.WorkingDirectory = '%INSTALL_DIR%'; ^
   $s.Description = 'Smart Daily & Future Task Dashboard'; ^
   $s.Save()"

:: Uninstall shortcut
copy /Y "%SCRIPT_DIR%Uninstall.bat" "%INSTALL_DIR%\Uninstall.bat" >nul
powershell -NoProfile -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $s = $ws.CreateShortcut('%STARTMENU%\Uninstall.lnk'); ^
   $s.TargetPath = '%INSTALL_DIR%\Uninstall.bat'; ^
   $s.WorkingDirectory = '%INSTALL_DIR%'; ^
   $s.Save()"

echo.
echo  ================================================
echo   ස්ථාපනය සාර්ථකයි! / Installation Successful
echo  ================================================
echo.
echo  Desktop සහ Start Menu එකේ shortcut එකක් ඇත.
echo  දත්ත සුරැකෙන්නේ: %%APPDATA%%\SmartTaskDashboard\
echo.
echo  දැන් Dashboard එක විවෘත කරන්නද? (Y/N)
set /p OPEN="> "
if /i "%OPEN%"=="Y" (
    start "" pythonw "%INSTALL_DIR%\task_dashboard.py"
)

echo.
pause
