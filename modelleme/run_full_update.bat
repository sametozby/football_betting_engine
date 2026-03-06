@echo off
cd /d "%~dp0"

echo ===================================
echo 1) Football-data guncelleniyor...
echo ===================================
python update_current_season_matched_bookmakers.py
if errorlevel 1 goto error

echo.
echo ===================================
echo 2) Odds API verisi cekiliyor...
echo ===================================
python odds_api_engine.py
if errorlevel 1 goto error

echo.
echo ===================================
echo 3) API fixtures master dosyaya ekleniyor...
echo ===================================
python append_api_fixtures_to_master_v4.py
if errorlevel 1 goto error

echo.
echo ===================================
echo 4) Pipeline kontrol ediliyor...
echo ===================================
python validate_pipeline.py
if errorlevel 1 goto error

echo.
echo ===================================
echo TUM GUNCELLEME ISLEMLERI TAMAMLANDI
echo ===================================
pause
exit /b 0

:error
echo.
echo ===================================
echo HATA OLUSTU - ISLEM DURDU
echo ===================================
pause
exit /b 1
