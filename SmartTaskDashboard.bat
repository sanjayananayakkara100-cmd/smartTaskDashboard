@echo off
rem Smart Task Dashboard launcher (Setup.exe මගින් install වේ)
where pyw >nul 2>nul && (start "" pyw -3 "%~dp0src\task_dashboard.py" & exit /b)
where py >nul 2>nul && (start "" py -3 "%~dp0src\task_dashboard.py" & exit /b)
where pythonw >nul 2>nul && (start "" pythonw "%~dp0src\task_dashboard.py" & exit /b)
echo Python හමු නොවීය. Setup.exe නැවත run කරන්න.
pause
