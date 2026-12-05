@echo off
setlocal
cd /d "%~dp0"
set "STUDIO_NODE=node.exe"
where node.exe >nul 2>&1
if errorlevel 1 set "STUDIO_NODE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
"%STUDIO_NODE%" -e "process.exit(Number(process.versions.node.split('.')[0]) < 24 ? 1 : 0)" >nul 2>&1
if errorlevel 1 (
  echo Asset Studio requires an available Node.js 24 or later runtime.
  echo Open this folder with the project's existing Node.js 24 toolchain or ask the owner to set it up.
  pause
  exit /b 1
)
"%STUDIO_NODE%" server.mjs --open %*
if errorlevel 1 (
  echo Studio could not start. Read the message above for the cause.
  pause
  exit /b 1
)
