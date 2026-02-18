import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

def create_sample_data():
    """Create sample data for testing."""
    
    # Create directories
    data_dir = Path('./data')
    (data_dir / 'ohlcv').mkdir(parents=True, exist_ok=True)
    (data_dir / 'fundamentals').mkdir(parents=True, exist_ok=True)
    (data_dir / 'index').mkdir(parents=True, exist_ok=True)
    
    # Generate dates (10 years of data)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365 * 10)
    dates = pd.date_range(start=start_date, end=end_date, freq='B')  # Business days
    
    symbols = ['THYAO', 'GARAN', 'EREGL', 'AKBNK', 'TUPRS', 'SISE', 'KCHOL', 'ASELS']
    
    print("📊 Örnek veri oluşturuluyor...")
    
    # Create OHLCV data for each symbol
    for symbol in symbols:
        print(f"  {symbol}...")
        
        # Generate price data with trend
        base_price = np.random.uniform(20, 100)
        trend = np.random.uniform(-0.0001, 0.0003)
        volatility = 0.02
        
        prices = []
        current_price = base_price
        
        for i in range(len(dates)):
            current_price = current_price * (1 + trend + np.random.normal(0, volatility))
            prices.append(current_price)
        
        df = pd.DataFrame({
            'date': dates,
            'open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
            'high': [p * (1 + np.random.uniform(0, 0.02)) for p in prices],
            'low': [p * (1 + np.random.uniform(-0.02, 0)) for p in prices],
            'close': prices,
            'volume': [int(np.random.uniform(1000000, 50000000)) for _ in prices]
        })
        
        df.to_csv(data_dir / 'ohlcv' / f'{symbol}.csv', index=False)
    
    # Create index data (XU100)
    print("  XU100...")
    index_base = 5000
    index_prices = []
    current = index_base
    
    for i in range(len(dates)):
        current = current * (1 + 0.0002 + np.random.normal(0, 0.015))
        index_prices.append(current)
    
    index_df = pd.DataFrame({
        'date': dates,
        'open': [p * (1 + np.random.uniform(-0.005, 0.005)) for p in index_prices],
        'high': [p * (1 + np.random.uniform(0, 0.01)) for p in index_prices],
        'low': [p * (1 + np.random.uniform(-0.01, 0)) for p in index_prices],
        'close': index_prices,
        'volume': [int(np.random.uniform(10000000, 500000000)) for _ in index_prices]
    })
    
    index_df.to_csv(data_dir / 'index' / 'XU100.csv', index=False)
    
    # Create sectors file
    print("  Sektörler...")
    sectors_df = pd.DataFrame({
        'symbol': symbols,
        'sector': ['Ulaştırma', 'Bankacılık', 'Metal Ana', 'Bankacılık', 
                  'Petrol', 'Cam', 'Holding', 'Savunma']
    })
    sectors_df.to_csv(data_dir / 'sectors.csv', index=False)
    
    print("✅ Örnek veri oluşturuldu!")
    print("\n📁 Veri klasörü yapısı:")
    print("data/")
    print("├── ohlcv/          (8 hisse senedi)")
    print("├── index/          (XU100)")
    print("└── sectors.csv")

if __name__ == '__main__':
    create_sample_data()
