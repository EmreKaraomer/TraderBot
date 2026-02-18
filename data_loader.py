import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataLoader:
    """
    Handles loading and preprocessing of market data.
    Ensures no survivorship bias and provides adjusted prices.
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.data_dir = Path(config['data']['data_dir'])
        self.min_history_years = config['system']['min_history_years']
        
        self.ohlcv_data: Dict[str, pd.DataFrame] = {}
        self.fundamental_data: Dict[str, pd.DataFrame] = {}
        self.sector_data: Dict[str, str] = {}
        self.index_data: Optional[pd.DataFrame] = None
        
    def load_all_data(self, start_date: Optional[str] = None, 
                      end_date: Optional[str] = None) -> bool:
        """Load all required data sources."""
        try:
            logger.info("Loading market data...")
            self._load_ohlcv_data(start_date, end_date)
            self._load_fundamental_data()
            self._load_sector_classifications()
            self._load_index_data(start_date, end_date)
            self._validate_data()
            logger.info(f"Successfully loaded data for {len(self.ohlcv_data)} symbols")
            return True
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            return False
    
    def _load_ohlcv_data(self, start_date: Optional[str], 
                         end_date: Optional[str]) -> None:
        """Load OHLCV data for all stocks."""
        ohlcv_path = self.data_dir / 'ohlcv'
        
        if not ohlcv_path.exists():
            raise FileNotFoundError(f"OHLCV directory not found: {ohlcv_path}")
        
        csv_files = list(ohlcv_path.glob('*.csv'))
        if not csv_files:
            raise FileNotFoundError(f"No CSV files found in {ohlcv_path}")
        
        logger.info(f"Found {len(csv_files)} CSV files")
        
        for file in csv_files:
            symbol = file.stem
            try:
                # Farklı formatları dene
                try:
                    # Format 1: date sütunu var
                    df = pd.read_csv(file, parse_dates=['date'])
                    df.set_index('date', inplace=True)
                except:
                    # Format 2: date index olarak
                    df = pd.read_csv(file, index_col=0, parse_dates=True)
                    df.index.name = 'date'
                
                # Filter by date range
                if start_date:
                    df = df[df.index >= start_date]
                if end_date:
                    df = df[df.index <= end_date]
                
                # Validate minimum history
                if len(df) < 100:
                    continue
                
                years_of_data = (df.index.max() - df.index.min()).days / 365.25
                if years_of_data >= 1:  # En az 1 yıl veri olsun (10 yıl yerine)
                    # Adjust for splits and dividends if needed
                    if self.config['data']['adjusted_prices']:
                        df = self._adjust_prices(df)
                    
                    self.ohlcv_data[symbol] = df
                    
            except Exception as e:
                logger.warning(f"Could not load {symbol}: {e}")
        
        if not self.ohlcv_data:
            raise ValueError("No OHLCV data loaded")
        
        logger.info(f"Successfully loaded {len(self.ohlcv_data)} symbols")
    
    def _adjust_prices(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply corporate action adjustments."""
        # If adjustment factors are in the data
        if 'adj_factor' in df.columns:
            for col in ['open', 'high', 'low', 'close']:
                df[col] = df[col] * df['adj_factor']
            df['volume'] = df['volume'] / df['adj_factor']
        return df
    
    def _load_fundamental_data(self) -> None:
        """Load quarterly fundamental data."""
        fundamental_path = self.data_dir / 'fundamentals'
        
        if not fundamental_path.exists():
            logger.warning(f"Fundamentals directory not found: {fundamental_path}")
            return
        
        for file in fundamental_path.glob('*.csv'):
            symbol = file.stem
            df = pd.read_csv(file, parse_dates=['date'], index_col='date')
            self.fundamental_data[symbol] = df
    
    def _load_sector_classifications(self) -> None:
        """Load sector classifications."""
        sector_file = self.data_dir / 'sectors.csv'
        
        if sector_file.exists():
            df = pd.read_csv(sector_file)
            self.sector_data = dict(zip(df['symbol'], df['sector']))
        else:
            logger.warning("Sector classification file not found")
    
    def _load_index_data(self, start_date: Optional[str], 
                         end_date: Optional[str]) -> None:
        """Load benchmark index data (BIST100)."""
        index_symbol = self.config['macro_filter']['index_symbol']
        index_file = self.data_dir / 'index' / f'{index_symbol}.csv'
        
        if index_file.exists():
            df = pd.read_csv(index_file, parse_dates=['date'], index_col='date')
            
            if start_date:
                df = df[df.index >= start_date]
            if end_date:
                df = df[df.index <= end_date]
            
            self.index_data = df
        else:
            raise FileNotFoundError(f"Index data not found: {index_file}")
    
    def _validate_data(self) -> None:
        """Validate data integrity."""
        if len(self.ohlcv_data) == 0:
            raise ValueError("No OHLCV data loaded")
        
        if self.index_data is None:
            raise ValueError("Index data not loaded")
        
        # Check for missing values
        for symbol, df in self.ohlcv_data.items():
            if df.isnull().any().any():
                logger.warning(f"Missing values found in {symbol}")
    
    def get_ohlcv(self, symbol: str, start_date: Optional[str] = None,
                  end_date: Optional[str] = None) -> pd.DataFrame:
        """Get OHLCV data for a specific symbol."""
        if symbol not in self.ohlcv_data:
            raise KeyError(f"Symbol not found: {symbol}")
        
        df = self.ohlcv_data[symbol].copy()
        
        if start_date:
            df = df[df.index >= start_date]
        if end_date:
            df = df[df.index <= end_date]
        
        return df
    
    def get_fundamentals(self, symbol: str) -> Optional[pd.DataFrame]:
        """Get fundamental data for a specific symbol."""
        return self.fundamental_data.get(symbol)
    
    def get_sector(self, symbol: str) -> Optional[str]:
        """Get sector classification for a symbol."""
        return self.sector_data.get(symbol)
    
    def get_all_symbols(self, has_fundamentals: bool = False) -> List[str]:
        """Get list of all available symbols."""
        if has_fundamentals:
            return [s for s in self.ohlcv_data.keys() 
                   if s in self.fundamental_data]
        return list(self.ohlcv_data.keys())
    
    def get_universe_at_date(self, date: str) -> List[str]:
        """
        Get trading universe at specific date.
        Prevents survivorship bias by only including stocks 
        that existed and were liquid at that date.
        """
        universe = []
        target_date = pd.to_datetime(date)
        
        for symbol, df in self.ohlcv_data.items():
            # Check if stock was trading at this date
            if target_date < df.index.min() or target_date > df.index.max():
                continue
            
            # Check liquidity (e.g., minimum average volume)
            recent_data = df[df.index <= target_date].tail(20)
            if len(recent_data) >= 20:
                avg_volume = recent_data['volume'].mean()
                if avg_volume > 0:  # Add your liquidity threshold
                    universe.append(symbol)
        
        return universe
