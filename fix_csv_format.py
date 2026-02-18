import pandas as pd
from pathlib import Path

def fix_csv_files():
    """CSV dosyalarındaki date index'ini düzelt."""
    data_dir = Path('./data')
    ohlcv_dir = data_dir / 'ohlcv'
    
    print("📊 CSV dosyaları düzeltiliyor...")
    
    fixed = 0
    for csv_file in ohlcv_dir.glob('*.csv'):
        try:
            # Dosyayı oku
            df = pd.read_csv(csv_file)
            
            # Eğer 'date' sütunu yoksa, index'i date yap
            if 'date' not in df.columns and 'Unnamed: 0' in df.columns:
                df = df.rename(columns={'Unnamed: 0': 'date'})
            elif 'date' not in df.columns and df.index.name != 'date':
                df.index.name = 'date'
                df = df.reset_index()
            
            # Tekrar kaydet (date sütunu ile)
            df.to_csv(csv_file, index=False)
            fixed += 1
            
            if fixed % 50 == 0:
                print(f"  ✓ {fixed} dosya düzeltildi...")
                
        except Exception as e:
            print(f"  ✗ {csv_file.name}: {e}")
    
    print(f"✅ {fixed} CSV dosyası düzeltildi!")
    
    # Index dosyasını da düzelt
    index_file = data_dir / 'index' / 'XU100.csv'
    if index_file.exists():
        df = pd.read_csv(index_file)
        if 'date' not in df.columns and 'Unnamed: 0' in df.columns:
            df = df.rename(columns={'Unnamed: 0': 'date'})
        df.to_csv(index_file, index=False)
        print("✅ XU100.csv düzeltildi!")

if __name__ == '__main__':
    fix_csv_files()
