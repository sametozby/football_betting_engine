# Football Betting Engine

Bu paket mevcut mimari korunarak toparlandı.

## Tek tık çalıştırma
1. `config.example.yaml` dosyasını `config.yaml` olarak kopyala.
2. `odds_api.api_key` alanını doldur veya `THE_ODDS_API_KEY` environment variable tanımla.
3. `run.bat` çalıştır.

## run.bat ne yapar
- Python kontrolü yapar
- requirements kurar
- `modelleme/run_full_update.bat` ile veri güncellemesini dener
- local raw/processed artefaktlarını ve SQLite veritabanını yeniler
- `streamlit run app.py` ile uygulamayı açar

## Varsayılan dataset
- `modelleme/merged_master_matched_bookmakers.xlsx`

## Notlar
- Odds API key yoksa update adımı hata vermez; mevcut dataset ile devam eder.
- Uygulama varsayılan dataset ile açılır, istersen sidebar'dan kendi Excel dosyanı da yükleyebilirsin.
- SQLite veritabanı: `database/football_betting_engine.db`
