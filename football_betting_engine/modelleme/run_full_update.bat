@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  set PYEXE=py
) else (
  set PYEXE=python
)

echo ===================================
echo 1) Football-data guncelleniyor...
echo ===================================
%PYEXE% update_current_season_matched_bookmakers.py
if errorlevel 1 goto error

echo.
echo ===================================
echo 2) Odds API verisi cekiliyor...
echo ===================================
%PYEXE% odds_api_engine.py
if errorlevel 1 goto error

echo.
echo ===================================
echo 3) API fixtures master dosyaya ekleniyor...
echo ===================================
%PYEXE% append_api_fixtures_to_master_v4.py
if errorlevel 1 goto error

echo.
echo ===================================
echo 4) Pipeline kontrol ediliyor...
echo ===================================
%PYEXE% validate_pipeline.py
if errorlevel 1 goto error

echo.
echo ===================================
echo TUM GUNCELLEME ISLEMLERI TAMAMLANDI
echo ===================================
exit /b 0

:error
echo.
echo ===================================
echo HATA OLUSTU - ISLEM DURDU
echo ===================================
exit /b 1
