import pandas as pd
import logging

logger = logging.getLogger(__name__)


class MacroFilter:
    """
    Macro market regime filter using BIST100 index.
    Determines if market conditions are favorable for trading.
    """
    
    def __init__(self, config: dict, data_loader):
        self.config = config['macro_filter']
        self.data_loader = data_loader
    
    def check_market_regime(self, date: str) -> bool:
        """
        Check if market regime allows trading.
        
        Returns True if all conditions are met:
        - Index > EMA200
        - EMA50 > EMA200
        - RSI > 45
        - ADX > 18
        """
        index_data = self.data_loader.index_data
        
        if index_data is None:
            logger.warning("Index data not available")
            return False
        
        # Get data up to date
        df = index_data[index_data.index <= date].copy()
        
        if len(df) < 200:
            return False
        
        # Calculate indicators
        df['ema50'] = df['close'].ewm(span=self.config['ema_fast'], adjust=False).mean()
        df['ema200'] = df['close'].ewm(span=self.config['ema_slow'], adjust=False).mean()
        df['rsi'] = self._calculate_rsi(df['close'])
        df['adx'] = self._calculate_adx(df)
        
        latest = df.iloc[-1]
        
        # Check conditions
        condition1 = latest['close'] > latest['ema200']
        condition2 = latest['ema50'] > latest['ema200']
        condition3 = latest['rsi'] > self.config['rsi_threshold']
        condition4 = latest['adx'] > self.config['adx_threshold']
        
        regime_ok = condition1 and condition2 and condition3 and condition4
        
        logger.info(f"Makro Filtre: {'✅ UYGUN' if regime_ok else '❌ UYGUN DEĞİL'}")
        logger.info(f"  Index > EMA200: {condition1}")
        logger.info(f"  EMA50 > EMA200: {condition2}")
        logger.info(f"  RSI > {self.config['rsi_threshold']}: {condition3}")
        logger.info(f"  ADX > {self.config['adx_threshold']}: {condition4}")
        
        return regime_ok
    
    def is_adx_disabled(self, date: str) -> bool:
        """Check if ADX is too low (< 15) to disable mid/long term entries."""
        index_data = self.data_loader.index_data[self.data_loader.index_data.index <= date].copy()
        
        if len(index_data) < 50:
            return True
        
        index_data['adx'] = self._calculate_adx(index_data)
        return index_data.iloc[-1]['adx'] < self.config['adx_disable_threshold']
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI."""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _calculate_adx(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ADX."""
        high = df['high']
        low = df['low']
        close = df['close']
        
        plus_dm = high.diff()
        minus_dm = -low.diff()
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0
        
        tr = pd.concat([high - low, 
                       abs(high - close.shift()), 
                       abs(low - close.shift())], axis=1).max(axis=1)
        
        atr = tr.rolling(period).mean()
        plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
        
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(period).mean()
        
        return adx
