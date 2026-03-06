@echo off
cd /d "%~dp0"
setlocal

where py >nul 2>nul
if %errorlevel%==0 (
  set PYEXE=py
) else (
  set PYEXE=python
)

echo ===================================
echo FOOTBALL BETTING ENGINE STARTING
echo ===================================

if not exist config.yaml (
  if exist config.example.yaml (
    copy /Y config.example.yaml config.yaml >nul
  )
)

echo Installing requirements...
%PYEXE% -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo Running data update pipeline...
call modelleme\run_full_update.bat
if errorlevel 1 (
  echo Update pipeline warning. Existing dataset ile devam edilecek.
)

echo.
echo Refreshing local artifacts and SQLite database...
%PYEXE% -c "from utils.pipeline import refresh_local_artifacts; refresh_local_artifacts(); print('Artifacts refreshed')"
if errorlevel 1 goto error

echo.
echo Starting Streamlit...
%PYEXE% -m streamlit run app.py
exit /b 0

:error
echo.
echo HATA OLUSTU - ISLEM DURDU
pause
exit /b 1
