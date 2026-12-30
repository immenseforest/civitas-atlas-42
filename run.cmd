@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0"
if errorlevel 1 goto :root_failed

if not exist "pyproject.toml" goto :missing_files
if not exist "uv.lock" goto :missing_files
if not exist "requirements.txt" goto :missing_files
if not exist "atlas\app.py" goto :missing_files
if not exist "web\shell.html" goto :missing_files
if not exist "data\indicators\manifest.json" goto :missing_files

set "PYTHONUTF8=1"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
set "UV_PYTHON_DOWNLOADS=never"
set "BASE_PY="
set "VENV_PY=.venv\Scripts\python.exe"

if exist "%VENV_PY%" goto :existing
if exist ".venv" goto :bad_venv

rem Use the installed Windows Python launcher only if it lists Python 3.12.
where py.exe >nul 2>nul
if errorlevel 1 goto :try_path
py -0p 2>nul | findstr /L /C:"3.12" >nul
if errorlevel 1 goto :try_path
for /f "delims=" %%P in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do set "BASE_PY=%%P"
if not defined BASE_PY goto :try_path
call :verify_python "%BASE_PY%"
if errorlevel 1 set "BASE_PY="
if defined BASE_PY goto :install

:try_path
rem Avoid opening the Microsoft Store execution alias instead of Python.
for /f "delims=" %%P in ('where python.exe 2^>nul') do call :candidate "%%P"
if not defined BASE_PY goto :no_python
goto :install

:existing
call :verify_python "%VENV_PY%"
if errorlevel 1 goto :bad_venv
call :check_imports
if not errorlevel 1 goto :launch
echo Existing environment is incomplete. Attempting a locked repair.
set "BASE_PY=%CD%\%VENV_PY%"

:install
echo Setting up pinned dependencies. The first install may need internet access.
where uv.exe >nul 2>nul
if errorlevel 1 goto :pip_setup
echo Using the installed uv with the frozen lock.
uv sync --frozen --no-dev --system-certs --no-python-downloads --python "%BASE_PY%"
if errorlevel 1 goto :pip_fallback
call :verify_python "%VENV_PY%"
if errorlevel 1 goto :bad_venv
call :check_imports
if errorlevel 1 goto :pip_fallback
goto :launch

:pip_fallback
echo uv could not prepare the complete environment. Trying the hash-locked pip requirements.

:pip_setup
if exist "%VENV_PY%" goto :pip_install
"%BASE_PY%" -m venv .venv
if errorlevel 1 goto :install_failed

:pip_install
call :verify_python "%VENV_PY%"
if errorlevel 1 goto :bad_venv
"%VENV_PY%" -m pip --version >nul 2>nul
if not errorlevel 1 goto :pip_requirements
"%VENV_PY%" -m ensurepip --upgrade
if errorlevel 1 goto :install_failed

:pip_requirements
"%VENV_PY%" -m pip install --disable-pip-version-check --require-hashes --only-binary=:all: -r requirements.txt
if errorlevel 1 goto :install_failed
call :check_imports
if errorlevel 1 goto :install_failed

:launch
echo.
echo Starting civitas-atlas-42 at http://127.0.0.1:8765/
echo Open that address in your browser. Keep this window open. Press Ctrl+C to stop.
echo.
"%VENV_PY%" -m uvicorn atlas.app:app --host 127.0.0.1 --port 8765 --no-access-log --no-proxy-headers
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto :server_failed
popd
endlocal & exit /b 0

:candidate
if defined BASE_PY exit /b 0
if /i "%~1"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" exit /b 0
call :verify_python "%~1"
if errorlevel 1 exit /b 0
set "BASE_PY=%~1"
exit /b 0

:verify_python
"%~1" -c "import sys, struct, platform; sys.exit(0 if sys.version_info[:2] == (3, 12) and struct.calcsize('P') == 8 and platform.machine().lower() in ('amd64', 'x86_64') else 1)" >nul 2>nul
exit /b %ERRORLEVEL%

:check_imports
"%VENV_PY%" -c "import duckdb, fastapi, httpx, numpy, pyarrow, pydantic, scipy, shiny, uvicorn"
exit /b %ERRORLEVEL%

:missing_files
echo ERROR: Required project files are missing. Extract the full source ZIP and run run.cmd from the folder containing atlas and uv.lock.
goto :failed

:no_python
echo ERROR: Installed 64-bit x86 Python 3.12 was not found. Install Python 3.12 from python.org, then launch again. No Python installer was started.
goto :failed

:bad_venv
echo ERROR: .venv is incomplete or is not a Windows x64 Python 3.12 environment.
echo Close other app windows. Rename .venv to .venv-old in this project, then launch again.
goto :failed

:install_failed
echo ERROR: Dependency installation failed. Check the messages above, network access, and available disk space.
echo The launcher never loosens the frozen lock or requirements hashes. If necessary rename .venv to .venv-old and retry.
goto :failed

:server_failed
echo ERROR: Studio exited with code %RC%. Read the messages above.
echo If port 8765 is in use, stop the other local studio or see WINDOWS.md.
goto :failed

:root_failed
echo ERROR: Cannot open the launcher folder. Extract the entire ZIP to a normal writable local folder.
pause
endlocal & exit /b 1

:failed
pause
popd
endlocal & exit /b 1
