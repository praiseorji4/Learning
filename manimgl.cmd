@echo off
rem Run 3Blue1Brown's ManimGL with this repo's own Python (.venv), from this folder.
rem   manimgl week01\lessons\lesson_02_elementary_rotations.py TurnAboutZ          live window
rem   manimgl week01\lessons\lesson_02_elementary_rotations.py TurnAboutZ -w -l    write a 480p video
rem In PowerShell type  .\manimgl  instead of  manimgl
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo The project environment .venv was not found next to this file.
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -m manip.manim_run %*
