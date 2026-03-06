@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py append_api_fixtures_to_master.py
) else (
    python append_api_fixtures_to_master.py
)
pause
