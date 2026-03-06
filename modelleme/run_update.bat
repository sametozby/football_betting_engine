@echo off
cd /d "%~dp0"

echo ==========================================
echo 2025-2026 sezon guncelleme basliyor...
echo ==========================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py update_current_season.py
) else (
    python update_current_season.py
)

echo.
echo Islem bitti.
pause
