@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONHOME="
set "PYTHONSAFEPATH="
set "PYTHONPATH="
set "NO_PROXY=localhost,127.0.0.1"
set "APP=demo.py"
set "PYEXE="
if exist ".venv\Scripts\python.exe" (
    set "PYEXE=%CD%\.venv\Scripts\python.exe"
    goto :run
)
for %%D in ("runtime" "..\runtime" "..\..\runtime") do (
    if exist "%%~fD\python\python.exe" if exist "%%~fD\NGUON.txt" (
        set "PYTHONHOME=%%~fD\python"
        set "PYTHONPATH=%%~fD\packages"
        set "PYEXE=%%~fD\python\python.exe"
        set "PYTHONNOUSERSITE=1"
        goto :run
    )
)
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    py -3 -u %APP%
    goto :done
)
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
    echo Cần Python 3.10 trở lên. Xem README.md để cài đặt.
    goto :error
)
set "PYEXE=python"
:run
"%PYEXE%" -u %APP%
:done
if errorlevel 1 goto :error
echo.
echo Nhấn Enter để đóng cửa sổ.
set /p "CLOSE="
popd
exit /b 0
:error
echo Không mở được chương trình. Xem hướng dẫn trong README.md.
pause
popd
exit /b 1
