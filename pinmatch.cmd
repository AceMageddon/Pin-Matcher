@echo off
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Pin Matcher is not installed yet, please run this once: py "%~dp0install.py"
  exit /b 1
)
goto nowhere 2>nul || "%~dp0.venv\Scripts\python.exe" "%~dp0main.py" %*
