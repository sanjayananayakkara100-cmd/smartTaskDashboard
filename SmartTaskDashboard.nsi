; Smart Task Dashboard - Setup.exe (NSIS)
; Python ස්ථාපිත නැත්නම් python.org වෙතින් ස්වයංක්‍රීයව install කරයි.
Unicode true
!include "MUI2.nsh"

!define APP_NAME    "Smart Task Dashboard"
!define APP_VERSION "1.0.0"
!define PY_VERSION  "3.12.7"
!define PY_URL      "https://www.python.org/ftp/python/${PY_VERSION}/python-${PY_VERSION}-amd64.exe"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "output\SmartTaskDashboard_Setup_${APP_VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\SmartTaskDashboard"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ShowInstDetails show

!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function CheckPython
    ; py launcher හෝ python ධාවනය වී tkinter ඇත්දැයි බලයි
    nsExec::Exec 'cmd /c py -3 -c "import tkinter" >nul 2>&1'
    Pop $0
    StrCmp $0 "0" py_ok
    nsExec::Exec 'cmd /c python -c "import tkinter" >nul 2>&1'
    Pop $0
    StrCmp $0 "0" py_ok

    DetailPrint "Python 3 හමු නොවීය. ස්වයංක්‍රීයව install කරමින්..."
    nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -UseBasicParsing -Uri ${PY_URL} -OutFile \"$TEMP\python-setup.exe\""'
    Pop $0
    StrCmp $0 "0" +3
        MessageBox MB_ICONSTOP "Python download අසාර්ථකයි. Internet සම්බන්ධතාවය පරීක්ෂා කර නැවත උත්සාහ කරන්න."
        Abort
    ExecWait '"$TEMP\python-setup.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_tcltk=1 Include_pip=0 Include_test=0' $0
    Delete "$TEMP\python-setup.exe"
    StrCmp $0 "0" py_ok
        MessageBox MB_ICONSTOP "Python install අසාර්ථකයි (code $0)."
        Abort
    py_ok:
FunctionEnd

Section "Install"
    SetOutPath "$INSTDIR\src"
    File "..\src\task_dashboard.py"

    SetOutPath "$INSTDIR"
    File "SmartTaskDashboard.bat"

    Call CheckPython

    CreateDirectory "$SMPROGRAMS\${APP_NAME}"
    CreateShortCut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\SmartTaskDashboard.bat" "" "" 0 SW_SHOWMINIMIZED
    CreateShortCut "$SMPROGRAMS\${APP_NAME}\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
    CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\SmartTaskDashboard.bat" "" "" 0 SW_SHOWMINIMIZED

    WriteUninstaller "$INSTDIR\Uninstall.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartTaskDashboard" "DisplayName" "${APP_NAME}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartTaskDashboard" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartTaskDashboard" "Publisher" "Smart Task"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartTaskDashboard" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartTaskDashboard" "UninstallString" "$\"$INSTDIR\Uninstall.exe$\""
SectionEnd

Section "Uninstall"
    Delete "$DESKTOP\${APP_NAME}.lnk"
    RMDir /r "$SMPROGRAMS\${APP_NAME}"
    Delete "$INSTDIR\SmartTaskDashboard.bat"
    Delete "$INSTDIR\src\task_dashboard.py"
    RMDir "$INSTDIR\src"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartTaskDashboard"
    ; Note: දත්ත (%APPDATA%\SmartTaskDashboard) ආරක්ෂිතව තබයි.
SectionEnd
