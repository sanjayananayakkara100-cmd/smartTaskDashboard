Smart Task Dashboard - Project Layout
=====================================
src/        task_dashboard.py          (main application)
installer/  Build_EXE.bat              (step 1: builds installer\dist\SmartTaskDashboard.exe)
            SmartTaskDashboard.iss     (step 2: Inno Setup -> Setup.exe)
            Install.bat                (Python ඇති පරිගණකවල සරල ස්ථාපනය)
            Uninstall.bat              (uninstall)
            INSTALL_SINHALA.txt        (සිංහල ස්ථාපන මාර්ගෝපදේශය)

Build order: installer\Build_EXE.bat  ->  open installer\SmartTaskDashboard.iss in Inno Setup and Compile.

ONE-CLICK SETUP (Windows):
  installer\Make_Setup.bat  -> EXE සාදා, Setup.exe එක installer\output\ තුළ සාදයි.
  (Python 3.8+ සහ Inno Setup 6 ස්ථාපිත විය යුතුයි.)

GITHUB (Python/Inno Setup install අවශ්‍ය නැත):
  1. මෙම ෆෝල්ඩරය GitHub repository එකකට upload කරන්න.
  2. Repository -> Actions -> "Build Setup.exe" -> Run workflow.
  3. මිනිත්තු කිහිපයකින් පසු, run එක ඇතුළේ "SmartTaskDashboard-Setup" artifact එක download කරන්න.
