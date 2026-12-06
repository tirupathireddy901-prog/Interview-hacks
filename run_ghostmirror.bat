@echo off
cd /d "%~dp0"
py ghostmirror.py
if errorlevel 1 pause
