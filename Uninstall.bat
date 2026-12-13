@echo off
chcp 65001 >nul
title Smart Task Dashboard - Uninstall
color 0C

:: Install folder එක ඇතුළෙන්ම මෙම ගොනුව run වෙන නිසා, තමාවම මකාගත නොහැක.
:: එමනිසා temp එකට copy කර වෙනම window එකක run කර, මුල් ගොනුව වසා දමයි.
if not "%~1"=="--tmp" (
    copy /Y "%~f0" "%TEMP%\STD_Uninstall.bat" >nul
    start "" cmd /c ""%TEMP%\STD_Uninstall.bat" --tmp"
    exit /b 0
)

echo.
echo  ================================================
echo   Smart Task Dashboard - Uninstall
echo  ================================================
echo.

set "INSTALL_DIR=%LOCALAPPDATA%\SmartTaskDashboard"
set "DESKTOP=%USERPROFILE%\Desktop"
set "STARTMENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Smart Task Dashboard"

echo මෙය program files පමණක් මකයි.
echo දත්ත (%%APPDATA%%\SmartTaskDashboard) ඉතිරි වේ.
echo.
set /p CONFIRM="Uninstall කරන්නද? (Y/N): "
if /i not "%CONFIRM%"=="Y" (
    echo Cancelled.
    pause
    exit /b 0
)

echo.
echo Removing shortcuts...
if exist "%DESKTOP%\Smart Task Dashboard.lnk" del /f /q "%DESKTOP%\Smart Task Dashboard.lnk"
if exist "%STARTMENU%" rd /s /q "%STARTMENU%"

echo Removing program files...
if exist "%INSTALL_DIR%" (
    rd /s /q "%INSTALL_DIR%"
)

echo.
echo Uninstall සාර්ථකයි.
echo.
echo දත්ත මකන්නට අවශ්‍ය නම් මෙම ෆෝල්ඩරය අතින් මකන්න:
echo   %APPDATA%\SmartTaskDashboard
echo.
pause
