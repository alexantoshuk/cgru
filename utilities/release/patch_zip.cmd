@echo off
rem Safely replace file(s) inside a CGRU release zip (Python zipfile).
rem See patch_zip.py for usage. Avoids .NET ZipArchive / Expand-Archive
rem empty-file corruption that breaks Keeper.

setlocal
set "SCRIPT_DIR=%~dp0"

if "%CGRU_PYTHONEXE%"=="" (
    if exist "%SCRIPT_DIR%..\..\python\python.exe" (
        set "CGRU_PYTHONEXE=%SCRIPT_DIR%..\..\python\python.exe"
    ) else (
        set "CGRU_PYTHONEXE=python"
    )
)

"%CGRU_PYTHONEXE%" "%SCRIPT_DIR%patch_zip.py" %*
exit /b %ERRORLEVEL%
