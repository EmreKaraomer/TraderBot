import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from scipy import stats
import logging

logger = logging.getLogger(__name__)


class FundamentalEngine:
    """
    Calculates fundamental scores using sector-based percentile ranking.
    Implements winsorization and z-score normalization.
    """
    
    def __init__(self, config: dict, data_loader):
        self.config = config['fundamental']
        self.data_loader = data_loader
        self.weights = self.config['weights']
        self.thresholds = self.config['thresholds']
        self.winsorize_limits = self.config['winsorize_limits']
        
        self.scores_cache: Dict[str, pd.DataFrame] = {}
    
    def calculate_scores(self, date: str, universe: List[str]) -> Dict[str, float]:
        """Calculate fundamental scores for all stocks in universe."""
        scores = {}
        
        # Group by sector
        sector_groups = self._group_by_sector(universe)
        
        for sector, symbols in sector_groups.items():
            sector_scores = self._calculate_sector_scores(symbols, date)
            scores.update(sector_scores)
        
        return scores
    
    def _group_by_sector(self, symbols: List[str]) -> Dict[str, List[str]]:
        """Group symbols by sector."""
        sector_groups = {}
        
        for symbol in symbols:
            sector = self.data_loader.get_sector(symbol)
            if sector:
                if sector not in sector_groups:
                    sector_groups[sector] = []
                sector_groups[sector].append(symbol)
        
        return sector_groups
    
    def _calculate_sector_scores(self, symbols: List[str], 
                                 date: str) -> Dict[str, float]:
        """Calculate scores for symbols within a sector."""
        # Collect fundamental metrics
        metrics_df = self._collect_metrics(symbols, date)
        
        if metrics_df.empty:
            return {symbol: 0 for symbol in symbols}
        
        # Calculate component scores
        profitability_scores = self._score_profitability(metrics_df)
        growth_scores = self._score_growth(metrics_df)
        valuation_scores = self._score_valuation(metrics_df)
        health_scores = self._score_financial_health(metrics_df)
        
        # Combine with weights
        total_scores = (
            profitability_scores * self.weights['profitability'] +
            growth_scores * self.weights['growth'] +
            valuation_scores * self.weights['valuation'] +
            health_scores * self.weights['financial_health']
        )
        
        return total_scores.to_dict()
    
    def _collect_metrics(self, symbols: List[str], date: str) -> pd.DataFrame:
        """Collect fundamental metrics for all symbols."""
        metrics = []
        target_date = pd.to_datetime(date)
        
        for symbol in symbols:
            fund_data = self.data_loader.get_fundamentals(symbol)
            
            if fund_data is None or fund_data.empty:
                continue
            
            # Get most recent quarterly data before target date
            recent_data = fund_data[fund_data.index <= target_date]
            
            if len(recent_data) < 4:  # Need at least 4 quarters
                continue
            
            latest = recent_data.iloc[-1]
            metrics.append({
                'symbol': symbol,
                'roe': latest.get('roe', np.nan),
                'roa': latest.get('roa', np.nan),
                'npm': latest.get('net_profit_margin', np.nan),
                'revenue_growth': self._calculate_growth(recent_data, 'revenue'),
                'earnings_growth': self._calculate_growth(recent_data, 'net_income'),
                'pe_ratio': latest.get('pe_ratio', np.nan),
                'pb_ratio': latest.get('pb_ratio', np.nan),
                'ev_ebitda': latest.get('ev_ebitda', np.nan),
                'current_ratio': latest.get('current_ratio', np.nan),
                'debt_to_equity': latest.get('debt_to_equity', np.nan),
                'free_cash_flow': latest.get('free_cash_flow', np.nan),
            })
        
        return pd.DataFrame(metrics).set_index('symbol')
    
    def _calculate_growth(self, df: pd.DataFrame, column: str) -> float:
        """Calculate YoY growth rate."""
        try:
            if len(df) < 4:
                return np.nan
            current = df[column].iloc[-1]
            previous = df[column].iloc[-4]  # 4 quarters ago
            if previous != 0 and not np.isnan(previous) and not np.isnan(current):
                return (current / previous - 1) * 100
        except:
            pass
        return np.nan
    
    def _score_profitability(self, metrics_df: pd.DataFrame) -> pd.Series:
        """Score profitability metrics (0-100)."""
        prof_cols = ['roe', 'roa', 'npm']
        
        scores = pd.Series(index=metrics_df.index, dtype=float)
        
        for col in prof_cols:
            if col in metrics_df.columns:
                col_scores = self._normalize_metric(metrics_df[col], higher_is_better=True)
                scores = scores.add(col_scores, fill_value=0)
        
        # Average across available metrics
        return scores / len(prof_cols) * 100
    
    def _score_growth(self, metrics_df: pd.DataFrame) -> pd.Series:
        """Score growth metrics (0-100)."""
        growth_cols = ['revenue_growth', 'earnings_growth']
        
        scores = pd.Series(index=metrics_df.index, dtype=float)
        
        for col in growth_cols:
            if col in metrics_df.columns:
                col_scores = self._normalize_metric(metrics_df[col], higher_is_better=True)
                scores = scores.add(col_scores, fill_value=0)
        
        return scores / len(growth_cols) * 100
    
    def _score_valuation(self, metrics_df: pd.DataFrame) -> pd.Series:
        """Score valuation metrics (0-100). Lower is better for ratios."""
        val_cols = ['pe_ratio', 'pb_ratio', 'ev_ebitda']
        
        scores = pd.Series(index=metrics_df.index, dtype=float)
        
        for col in val_cols:
            if col in metrics_df.columns:
                col_scores = self._normalize_metric(metrics_df[col], higher_is_better=False)
                scores = scores.add(col_scores, fill_value=0)
        
        return scores / len(val_cols) * 100
    
    def _score_financial_health(self, metrics_df: pd.DataFrame) -> pd.Series:
        """Score financial health metrics (0-100)."""
        scores = pd.Series(index=metrics_df.index, dtype=float)
        
        # Current ratio (higher is better)
        if 'current_ratio' in metrics_df.columns:
            scores += self._normalize_metric(metrics_df['current_ratio'], 
                                            higher_is_better=True) * 40
        
        # Debt to equity (lower is better)
        if 'debt_to_equity' in metrics_df.columns:
            scores += self._normalize_metric(metrics_df['debt_to_equity'], 
                                            higher_is_better=False) * 30
        
        # Free cash flow (higher is better)
        if 'free_cash_flow' in metrics_df.columns:
            scores += self._normalize_metric(metrics_df['free_cash_flow'], 
                                            higher_is_better=True) * 30
        
        return scores
    
    def _normalize_metric(self, series: pd.Series, 
                         higher_is_better: bool = True) -> pd.Series:
        """
        Normalize metric using winsorization and percentile ranking.
        Returns scores between 0 and 1.
        """
        # Remove NaN and infinite values
        clean_series = series.replace([np.inf, -np.inf], np.nan).dropna()
        
        if len(clean_series) < 2:
            return pd.Series(0.5, index=series.index)
        
        # Winsorize outliers
        lower, upper = self.winsorize_limits
        clean_series = stats.mstats.winsorize(clean_series, limits=(lower, upper))
        
        # Calculate percentile ranks
        ranks = clean_series.rank(pct=True)
        
        if not higher_is_better:
            ranks = 1 - ranks
        
        # Map back to original index
        result = pd.Series(index=series.index, dtype=float)
        result.loc[clean_series.index] = ranks
        result.fillna(0.5, inplace=True)
        
        return result
    
    def get_threshold(self, strategy_type: str) -> float:
        """Get minimum fundamental score threshold for strategy type."""
        return self.thresholds.get(strategy_type, 60)
    
    def filter_by_fundamentals(self, scores: Dict[str, float], 
                              strategy_type: str) -> List[str]:
        """Filter symbols that meet fundamental threshold."""
        threshold = self.get_threshold(strategy_type)
        return [symbol for symbol, score in scores.items() if score >= threshold]
