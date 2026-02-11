@echo off
cd /d %~dp0
py -3 -m pip install -r requirements_windows.txt
py -3 -m pip install pyinstaller
py -3 -m PyInstaller --onefile --noconsole windows_stereo_recorder.py --name StereoRecorder
echo.
echo Build done. EXE is in dist\StereoRecorder.exe
