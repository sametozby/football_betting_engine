import pandas as pd
import requests
import io

MASTER_FILE = "merged_b365_closing.xlsx"
DOWNLOAD_URL = "https://www.football-data.co.uk/mmz4281/2526/all-euro-data-2025-2026.xlsx"

print("======================================")
print("Football-data 2025-2026 indiriliyor...")
print("Kaynak:", DOWNLOAD_URL)
print("======================================")

# Excel indir
response = requests.get(DOWNLOAD_URL)

if response.status_code != 200:
    print("❌ Dosya indirilemedi!")
    exit()

print("✔ Dosya indirildi")

excel_data = io.BytesIO(response.content)

# tüm sheetleri oku
xls = pd.ExcelFile(excel_data)
sheets = xls.sheet_names

print("Bulunan lig sheetleri:", sheets)

dfs = []

for sheet in sheets:
    print("Sheet okunuyor:", sheet)

    df = pd.read_excel(xls, sheet_name=sheet)

    df["Season"] = "2025-2026"

    # BOM hatası varsa düzelt
    if "ï»¿Div" in df.columns:
        df.rename(columns={"ï»¿Div": "Div"}, inplace=True)

    # gerekli kolonlar
    keep_cols = [
        "Div","Season","Date","Time","HomeTeam","AwayTeam",
        "FTHG","FTAG","FTR","HTHG","HTAG","HTR",
        "HS","AS","HST","AST",
        "HF","AF","HC","AC","HY","AY","HR","AR",
        "B365CH","B365CD","B365CA"
    ]

    df = df[[c for c in keep_cols if c in df.columns]]

    dfs.append(df)

new_data = pd.concat(dfs, ignore_index=True)

print("Yeni sezon satır sayısı:", len(new_data))

# master dosya oku
print("Master dosya okunuyor:", MASTER_FILE)
master = pd.read_excel(MASTER_FILE)

print("Eski 2025-2026 sezonu siliniyor...")
master = master[master["Season"] != "2025-2026"]

print("Yeni sezon ekleniyor...")

master = pd.concat([master, new_data], ignore_index=True)

print("Dosya kaydediliyor...")

master.to_excel(MASTER_FILE, index=False)

print("======================================")
print("✔ 2025-2026 güncellendi")
print("✔ Master dosya başarıyla güncellendi")
print("======================================")