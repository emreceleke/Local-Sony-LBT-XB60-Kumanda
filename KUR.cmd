@echo off
cd /d "%~dp0"
chcp 65001 >nul
"app\python.exe" -B -X utf8 "app\start.py" install
if errorlevel 1 pause
