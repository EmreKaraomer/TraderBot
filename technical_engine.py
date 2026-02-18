import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class TechnicalEngine:
    """
    Multi-horizon technical analysis engine.
    Generates signals for short, mid, and long-term strategies.
    """
    
    def __init__(self, config: dict, data_loader):
        self.config = config['technical']
        self.scoring_config = config['scoring']
        self.data_loader = data_loader
        
        self.indicators_cache: Dict[str, pd.DataFrame] = {}
    
    def calculate_indicators(self, symbol: str) -> pd.DataFrame:
        """Calculate all technical indicators for a symbol."""
        if symbol in self.indicators_cache:
            return self.indicators_cache[symbol]
        
        df = self.data_loader.get_ohlcv(symbol).copy()
        
        # EMAs
        df['ema20'] = df['close'].ewm(span=20, adjust=False).mean()
        df['ema50'] = df['close'].ewm(span=50, adjust=False).mean()
        df['ema100'] = df['close'].ewm(span=100, adjust=False).mean()
        df['ema200'] = df['close'].ewm(span=200, adjust=False).mean()
        
        # RSI
        df['rsi'] = self._calculate_rsi(df['close'])
        
        # MACD
        df['macd'], df['macd_signal'], df['macd_hist'] = self._calculate_macd(df['close'])
        
        # ADX
        df['adx'] = self._calculate_adx(df)
        
        # ATR
        df['atr'] = self._calculate_atr(df)
        
        # Volume indicators
        df['volume_sma20'] = df['volume'].rolling(20).mean()
        df['volume_sma50'] = df['volume'].rolling(50).mean()
        
        # Highs/Lows
        df['high_60'] = df['high'].rolling(60).max()
        df['high_120'] = df['high'].rolling(120).max()
        
        self.indicators_cache[symbol] = df
        
        return df
    
    def generate_signals(self, symbol: str, date: str, 
                        strategy_type: str) -> Tuple[bool, Dict]:
        """
        Generate entry signal for specific strategy type.
        Returns (signal, signal_info)
        """
        df = self.calculate_indicators(symbol)
        
        # Get data up to target date
        df = df[df.index <= date]
        
        if len(df) < 200:  # Minimum data requirement
            return False, {}
        
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        if strategy_type == 'short_term':
            return self._short_term_signal(df, latest, prev)
        elif strategy_type == 'mid_term':
            return self._mid_term_signal(df, latest, prev)
        elif strategy_type == 'long_term':
            return self._long_term_signal(df, latest, prev)
        
        return False, {}
    
    def _short_term_signal(self, df: pd.DataFrame, 
                          latest: pd.Series, prev: pd.Series) -> Tuple[bool, Dict]:
        """Short-term strategy (3-15 days)."""
        config = self.config['short_term']
        
        # Trend: EMA20 > EMA50
        trend = latest['ema20'] > latest['ema50']
        
        # RSI cross above 40
        rsi_signal = (prev['rsi'] <= config['rsi_entry'] and 
                     latest['rsi'] > config['rsi_entry'])
        
        # MACD histogram positive
        macd_positive = latest['macd_hist'] > 0
        
        # Pullback to EMA20 or Fib levels
        pullback = self._check_pullback(df.tail(10), latest)
        
        # Volume confirmation
        volume_ok = latest['volume'] > config['volume_multiplier'] * latest['volume_sma20']
        
        # Calculate technical score
        score = self._calculate_technical_score(df, latest, 'short_term')
        
        signal = (trend and rsi_signal and macd_positive and 
                 (pullback or score >= self.scoring_config['signal_threshold']) and 
                 volume_ok)
        
        info = {
            'type': 'short_term',
            'score': score,
            'entry_price': latest['close'],
            'atr': latest['atr'],
            'stop_loss': latest['close'] - config['atr_stop'] * latest['atr'],
            'take_profit': latest['close'] + config['risk_reward'] * config['atr_stop'] * latest['atr'],
        }
        
        return signal, info
    
    def _mid_term_signal(self, df: pd.DataFrame, 
                        latest: pd.Series, prev: pd.Series) -> Tuple[bool, Dict]:
        """Mid-term strategy (1-3 months)."""
        config = self.config['mid_term']
        
        # Trend: EMA50 > EMA200
        trend = latest['ema50'] > latest['ema200']
        
        # 60-day breakout
        breakout = latest['close'] > latest['high_60']
        
        # ADX > 20
        adx_ok = latest['adx'] > config['adx_threshold']
        
        # Volume expansion
        volume_ok = latest['volume'] > config['volume_multiplier'] * latest['volume_sma50']
        
        # Relative strength
        rs = self._calculate_relative_strength(df, 60)
        rs_ok = rs > config['relative_strength']
        
        # Calculate technical score
        score = self._calculate_technical_score(df, latest, 'mid_term')
        
        signal = (trend and (breakout or score >= self.scoring_config['signal_threshold']) and 
                 adx_ok and volume_ok and rs_ok)
        
        info = {
            'type': 'mid_term',
            'score': score,
            'entry_price': latest['close'],
            'atr': latest['atr'],
            'stop_loss': latest['close'] - config['atr_stop'] * latest['atr'],
            'take_profit': latest['close'] + config['risk_reward'] * config['atr_stop'] * latest['atr'],
            'relative_strength': rs,
        }
        
        return signal, info
    
    def _long_term_signal(self, df: pd.DataFrame, 
                         latest: pd.Series, prev: pd.Series) -> Tuple[bool, Dict]:
        """Long-term strategy (3-12 months)."""
        config = self.config['long_term']
        
        # Trend: EMA100 > EMA200
        trend = latest['ema100'] > latest['ema200']
        
        # 120-day consolidation breakout
        breakout = latest['close'] > latest['high_120']
        consolidation = self._check_consolidation(df.tail(120))
        
        # RSI in range 55-65
        rsi_ok = config['rsi_range'][0] <= latest['rsi'] <= config['rsi_range'][1]
        
        # ADX > 25
        adx_ok = latest['adx'] > config['adx_threshold']
        
        # Calculate technical score
        score = self._calculate_technical_score(df, latest, 'long_term')
        
        signal = (trend and (breakout and consolidation) and rsi_ok and adx_ok and
                 score >= self.scoring_config['signal_threshold'])
        
        info = {
            'type': 'long_term',
            'score': score,
            'entry_price': latest['close'],
            'atr': latest['atr'],
            'stop_loss': latest['close'] - config['atr_stop'] * latest['atr'],
            'take_profit': latest['close'] + config['risk_reward'] * config['atr_stop'] * latest['atr'],
        }
        
        return signal, info
    
    def check_exit(self, symbol: str, date: str, position: Dict) -> Tuple[bool, str]:
        """Check if position should be exited."""
        df = self.calculate_indicators(symbol)
        df = df[df.index <= date]
        
        if len(df) == 0:
            return False, ""
        
        latest = df.iloc[-1]
        strategy_type = position['type']
        
        if strategy_type == 'short_term':
            return self._check_short_exit(latest, position)
        elif strategy_type == 'mid_term':
            return self._check_mid_exit(df, latest, position)
        elif strategy_type == 'long_term':
            return self._check_long_exit(df, latest, position)
        
        return False, ""
    
    def _check_short_exit(self, latest: pd.Series, position: Dict) -> Tuple[bool, str]:
        """Check short-term exit conditions."""
        config = self.config['short_term']
        
        # RSI overbought
        if latest['rsi'] > config['rsi_exit']:
            return True, "RSI_OVERBOUGHT"
        
        # EMA20 breakdown
        if latest['close'] < latest['ema20']:
            return True, "EMA20_BREAKDOWN"
        
        # Stop loss
        if latest['close'] <= position['stop_loss']:
            return True, "STOP_LOSS"
        
        # Take profit
        if latest['close'] >= position['take_profit']:
            return True, "TAKE_PROFIT"
        
        return False, ""
    
    def _check_mid_exit(self, df: pd.DataFrame, latest: pd.Series, 
                       position: Dict) -> Tuple[bool, str]:
        """Check mid-term exit conditions."""
        # EMA50 breakdown
        if latest['close'] < latest['ema50']:
            return True, "EMA50_BREAKDOWN"
        
        # Bearish divergence
        if self._check_bearish_divergence(df.tail(20)):
            return True, "BEARISH_DIVERGENCE"
        
        # Trailing stop
        if latest['close'] <= position['stop_loss']:
            return True, "STOP_LOSS"
        
        # Take profit
        if latest['close'] >= position['take_profit']:
            return True, "TAKE_PROFIT"
        
        return False, ""
    
    def _check_long_exit(self, df: pd.DataFrame, latest: pd.Series, 
                        position: Dict) -> Tuple[bool, str]:
        """Check long-term exit conditions."""
        config = self.config['long_term']
        
        # EMA100 breakdown
        if latest['close'] < latest['ema100']:
            # Check if it's been 2 weeks
            recent = df.tail(10)
            if (recent['close'] < recent['ema100']).sum() >= 10:
                return True, "EMA100_BREAKDOWN"
        
        # RSI extreme
        if latest['rsi'] > 80:
            return True, "RSI_EXTREME"
        
        # Stop loss
        if latest['close'] <= position['stop_loss']:
            return True, "STOP_LOSS"
        
        # Take profit
        if latest['close'] >= position['take_profit']:
            return True, "TAKE_PROFIT"
        
        return False, ""
    
    def _calculate_technical_score(self, df: pd.DataFrame, 
                                   latest: pd.Series, strategy_type: str) -> float:
        """Calculate technical score (0-100) based on multiple factors."""
        weights = self.scoring_config['weights']
        
        # Trend score
        trend_score = self._score_trend(df, latest, strategy_type)
        
        # Momentum score
        momentum_score = self._score_momentum(latest)
        
        # Volume score
        volume_score = self._score_volume(df, latest)
        
        # Structure score
        structure_score = self._score_structure(df, latest)
        
        total_score = (
            trend_score * weights['trend'] +
            momentum_score * weights['momentum'] +
            volume_score * weights['volume'] +
            structure_score * weights['structure']
        ) * 100
        
        return min(100, max(0, total_score))
    
    def _score_trend(self, df: pd.DataFrame, latest: pd.Series, 
                    strategy_type: str) -> float:
        """Score trend strength (0-1)."""
        score = 0
        
        # EMA alignment
        if strategy_type == 'short_term':
            if latest['ema20'] > latest['ema50']:
                score += 0.5
            if latest['close'] > latest['ema20']:
                score += 0.3
        elif strategy_type == 'mid_term':
            if latest['ema50'] > latest['ema200']:
                score += 0.5
            if latest['close'] > latest['ema50']:
                score += 0.3
        else:  # long_term
            if latest['ema100'] > latest['ema200']:
                score += 0.5
            if latest['close'] > latest['ema100']:
                score += 0.3
        
        # Trend slope
        ema_col = 'ema20' if strategy_type == 'short_term' else 'ema50'
        slope = (latest[ema_col] - df[ema_col].iloc[-20]) / df[ema_col].iloc[-20]
        score += min(0.2, max(0, slope * 10))
        
        return min(1.0, score)
    
    def _score_momentum(self, latest: pd.Series) -> float:
        """Score momentum indicators (0-1)."""
        score = 0
        
        # RSI
        if 40 < latest['rsi'] < 70:
            score += 0.4
        elif latest['rsi'] >= 50:
            score += 0.2
        
        # MACD
        if latest['macd_hist'] > 0:
            score += 0.3
            if latest['macd'] > latest['macd_signal']:
                score += 0.2
        
        # ADX
        if latest['adx'] > 25:
            score += 0.1
        
        return min(1.0, score)
    
    def _score_volume(self, df: pd.DataFrame, latest: pd.Series) -> float:
        """Score volume characteristics (0-1)."""
        score = 0
        
        # Current volume vs average
        vol_ratio = latest['volume'] / latest['volume_sma20']
        if vol_ratio > 1.5:
            score += 0.5
        elif vol_ratio > 1.0:
            score += 0.3
        
        # Volume trend
        recent_vol = df['volume'].tail(10).mean()
        older_vol = df['volume'].iloc[-30:-10].mean()
        if recent_vol > older_vol:
            score += 0.5
        
        return min(1.0, score)
    
    def _score_structure(self, df: pd.DataFrame, latest: pd.Series) -> float:
        """Score price structure (0-1)."""
        score = 0
        
        # Price vs recent high
        recent_high = df['high'].tail(20).max()
        if latest['close'] / recent_high > 0.95:
            score += 0.5
        
        # Higher lows pattern
        lows = df['low'].tail(10).values
        if len(lows) >= 3:
            if lows[-1] > lows[-3]:
                score += 0.5
        
        return min(1.0, score)
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI indicator."""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _calculate_macd(self, prices: pd.Series) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate MACD indicator."""
        ema12 = prices.ewm(span=12, adjust=False).mean()
        ema26 = prices.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal
        return macd, signal, histogram
    
    def _calculate_adx(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ADX indicator."""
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
    
    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ATR indicator."""
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr = pd.concat([high - low,
                       abs(high - close.shift()),
                       abs(low - close.shift())], axis=1).max(axis=1)
        
        return tr.rolling(period).mean()
    
    def _check_pullback(self, df: pd.DataFrame, latest: pd.Series) -> bool:
        """Check if price pulled back to support level."""
        # Check if price is near EMA20 or Fibonacci levels
        if abs(latest['close'] - latest['ema20']) / latest['ema20'] < 0.02:
            return True
        return False
    
    def _calculate_relative_strength(self, df: pd.DataFrame, period: int) -> float:
        """Calculate relative strength vs index."""
        if len(df) < period:
            return 1.0
        
        stock_return = (df['close'].iloc[-1] / df['close'].iloc[-period] - 1)
        
        # Get index data
        index_data = self.data_loader.index_data
        if index_data is not None and len(index_data) >= period:
            index_return = (index_data['close'].iloc[-1] / index_data['close'].iloc[-period] - 1)
            return (1 + stock_return) / (1 + index_return)
        
        return 1.0
    
    def _check_consolidation(self, df: pd.DataFrame) -> bool:
        """Check if price was consolidating."""
        if len(df) < 20:
            return False
        
        high = df['high'].max()
        low = df['low'].min()
        range_pct = (high - low) / low
        
        return range_pct < 0.25  # Less than 25% range
    
    def _check_bearish_divergence(self, df: pd.DataFrame) -> bool:
        """Check for bearish divergence between price and RSI."""
        if len(df) < 10:
            return False
        
        # Simple check: price making higher highs but RSI making lower highs
        price_trend = df['close'].iloc[-1] > df['close'].iloc[-10]
        rsi_trend = df['rsi'].iloc[-1] < df['rsi'].iloc[-10]
        
        return price_trend and rsi_trend