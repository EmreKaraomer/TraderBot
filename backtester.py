import pandas as pd
import logging
from typing import Dict, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class Backtester:
    """
    Event-driven backtesting engine.
    Simulates trading with realistic commission and slippage.
    """
    
    def __init__(self, config: dict, data_loader):
        self.config = config['backtest']
        self.data_loader = data_loader
        
        self.commission_rate = self.config['commission_rate']
        self.slippage_pct = self.config['slippage_pct']
        
        # Engines (set externally)
        self.macro_filter = None
        self.fundamental_engine = None
        self.technical_engine = None
        self.risk_engine = None
    
    def set_engines(self, macro_filter, fundamental_engine, 
                   technical_engine, risk_engine):
        """Set trading engines."""
        self.macro_filter = macro_filter
        self.fundamental_engine = fundamental_engine
        self.technical_engine = technical_engine
        self.risk_engine = risk_engine
    
    def run(self, start_date: str, end_date: str) -> Dict:
        """Run backtest simulation."""
        logger.info(f"Starting backtest: {start_date} to {end_date}")
        
        # Initialize portfolio
        from portfolio_engine import PortfolioEngine
        portfolio = PortfolioEngine(self.config, self.data_loader)
        
        # Get trading dates
        index_data = self.data_loader.index_data
        dates = index_data[(index_data.index >= start_date) & 
                          (index_data.index <= end_date)].index
        
        for current_date in dates:
            date_str = current_date.strftime('%Y-%m-%d')
            
            # Update existing positions
            for symbol in list(portfolio.positions.keys()):
                try:
                    df = self.data_loader.get_ohlcv(symbol)
                    if date_str in df.index:
                        current_price = df.loc[date_str, 'close']
                        portfolio.update_position(symbol, current_price)
                        
                        # Check exit conditions
                        should_exit, reason = self.technical_engine.check_exit(
                            symbol, date_str, portfolio.positions[symbol]
                        )
                        
                        if should_exit:
                            exit_price = current_price * (1 - self.slippage_pct)
                            exit_price -= exit_price * self.commission_rate
                            portfolio.close_position(symbol, exit_price, reason)
                except Exception as e:
                    logger.error(f"Error updating {symbol}: {e}")
            
            # Check for new signals
            if not self.macro_filter.check_market_regime(date_str):
                continue
            
            universe = self.data_loader.get_universe_at_date(date_str)
            fundamental_scores = self.fundamental_engine.calculate_scores(date_str, universe)
            
            all_signals = []
            for strategy_type in ['short_term', 'mid_term', 'long_term']:
                eligible = self.fundamental_engine.filter_by_fundamentals(
                    fundamental_scores, strategy_type
                )
                
                for symbol in eligible:
                    try:
                        signal, info = self.technical_engine.generate_signals(
                            symbol, date_str, strategy_type
                        )
                        
                        if signal:
                            position_size = self.risk_engine.calculate_position_size(
                                info['entry_price'],
                                info['stop_loss'],
                                strategy_type,
                                portfolio.get_total_value()
                            )
                            
                            signal_data = {
                                'symbol': symbol,
                                'position_size': position_size,
                                'type': strategy_type,
                                **info
                            }
                            all_signals.append(signal_data)
                    except:
                        continue
            
            # Rank and select signals
            ranked_signals = portfolio.rank_signals(all_signals)
            selected_signals = portfolio.select_signals(ranked_signals)
            
            # Enter positions
            for signal in selected_signals:
                if signal['symbol'] not in portfolio.positions:
                    entry_price = signal['entry_price'] * (1 + self.slippage_pct)
                    entry_price += entry_price * self.commission_rate
                    
                    portfolio.add_position(
                        signal['symbol'],
                        entry_price,
                        signal['position_size'],
                        signal['type'],
                        signal['stop_loss'],
                        signal['take_profit']
                    )
            
            # Record equity
            portfolio.equity_curve.append(portfolio.get_total_value())
        
        # Return results
        results = portfolio.get_performance_metrics()
        logger.info(f"Backtest complete. CAGR: {results['cagr']:.2%}, Sharpe: {results['sharpe_ratio']:.2f}")
        
        return results
