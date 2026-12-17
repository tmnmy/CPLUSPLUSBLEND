@echo off
setlocal
if /i "%~1"=="engine" (
  "%ZIG%" c++ -std=c++17 -O2 -shared "%~dp0renderer.cpp" -ld3d11 -ldxgi -ld3dcompiler_47 -o Guide.dll
  if errorlevel 1 exit /b 1
  if exist renderer.lib copy /Y renderer.lib Guide.lib >nul
) else (
  "%ZIG%" c++ -std=c++17 -O2 -I"%~dp0." "%~2" Guide.lib -o "%~3.exe"
)
exit /b %errorlevel%
