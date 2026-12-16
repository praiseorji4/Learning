@echo off
rem Start Robotics Study Studio with this repo's own Python (.venv), from anywhere.
rem Usage: type  studio  in this folder, or double-click this file.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The project environment .venv was not found in %CD%.
  echo Create it once with:  python -m venv .venv  then  .venv\Scripts\python -m pip install -e ".[dev,studio]"
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m studio %*
if errorlevel 1 pause
