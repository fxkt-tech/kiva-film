@echo off
rem Wrapper so Blender 5.3 can be invoked without adding it to PATH.
rem Override if needed: set BLENDER_EXE=D:\path\to\blender.exe
if not defined BLENDER_EXE set "BLENDER_EXE=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
if not exist "%BLENDER_EXE%" (
  echo [kiva-film] Blender 5.3 not found at "%BLENDER_EXE%"
  echo [kiva-film] Set BLENDER_EXE to the correct blender.exe path.
  exit /b 1
)
"%BLENDER_EXE%" %*
