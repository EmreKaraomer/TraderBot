import pandas as pd
import logging
from typing import Dict, List
from datetime import datetime

logger = logging.getLogger(__name__)


class PortfolioEngine:
    """
    Portfolio management engine.
    Handles position tracking, ranking, and allocation.
    """
    
    def __init__(self, config: dict, data_loader):
        self.config = config['portfolio']
        self.data_loader = data_loader
        
        self.initial_capital = config['backtest']['initial_capital']
        self.cash = self.initial_capital
        self.positions: Dict[str, Dict] = {}
        self.closed_trades: List[Dict] = []
        self.equity_curve = [self.initial_capital]
        
    def get_total_value(self) -> float:
        """Get total portfolio value."""
        positions_value = sum(pos['current_value'] for pos in self.positions.values())
        return self.cash + positions_value
    
    def get_status(self) -> Dict:
        """Get current portfolio status."""
        total_value = self.get_total_value()
        positions_value = total_value - self.cash
        
        winning_positions = sum(1 for pos in self.positions.values() if pos['pnl'] > 0)
        losing_positions = len(self.positions) - winning_positions
        
        # Calculate returns
        daily_return = 0
        if len(self.equity_curve) > 1:
            daily_return = (self.equity_curve[-1] / self.equity_curve[-2]) - 1
        
        total_return = (total_value / self.initial_capital) - 1
        
        # Format positions
        positions_list = []
        for symbol, pos in self.positions.items():
            positions_list.append({
                'symbol': symbol,
                'shares': pos['shares'],
                'entry_price': pos['entry_price'],
                'current_price': pos['current_price'],
                'value': pos['current_value'],
                'pnl': pos['pnl'],
                'pnl_pct': pos['pnl_pct'],
                'return': pos['pnl_pct']
            })
        
        return {
            'total_value': total_value,
            'cash': self.cash,
            'invested': positions_value,
            'position_count': len(self.positions),
            'winning_positions': winning_positions,
            'losing_positions': losing_positions,
            'daily_return': daily_return,
            'total_return': total_return,
            'positions': positions_list
        }
    
    def get_performance_metrics(self) -> Dict:
        """Calculate performance metrics."""
        equity_series = pd.Series(self.equity_curve)
        returns = equity_series.pct_change().dropna()
        
        # CAGR
        total_return = (equity_series.iloc[-1] / equity_series.iloc[0]) - 1
        years = len(equity_series) / 252  # Assuming daily data
        cagr = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # Max Drawdown
        cumulative = (1 + returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Sharpe Ratio
        sharpe_ratio = returns.mean() / returns.std() * (252 ** 0.5) if returns.std() > 0 else 0
        
        # Sortino Ratio
        downside_returns = returns[returns < 0]
        sortino_ratio = returns.mean() / downside_returns.std() * (252 ** 0.5) if len(downside_returns) > 0 else 0
        
        # Trade statistics
        winning_trades = [t for t in self.closed_trades if t['pnl'] > 0]
        losing_trades = [t for t in self.closed_trades if t['pnl'] <= 0]
        
        win_rate = len(winning_trades) / len(self.closed_trades) if self.closed_trades else 0
        avg_win = sum(t['pnl_pct'] for t in winning_trades) / len(winning_trades) if winning_trades else 0
        avg_loss = sum(t['pnl_pct'] for t in losing_trades) / len(losing_trades) if losing_trades else 0
        expectancy = (win_rate * avg_win) + ((1 - win_rate) * avg_loss)
        
        return {
            'cagr': cagr,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'expectancy': expectancy,
            'total_trades': len(self.closed_trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'start_date': datetime.now().strftime('%Y-%m-%d'),
            'end_date': datetime.now().strftime('%Y-%m-%d'),
            'equity_curve': self.equity_curve
        }
    
    def rank_signals(self, signals: List[Dict]) -> List[Dict]:
        """Rank signals based on multiple factors."""
        if not signals:
            return []
        
        weights = self.config['ranking_weights']
        
        for signal in signals:
            # Calculate composite rank score
            score = (
                signal.get('fundamental_score', 0) * weights['fundamental_score'] +
                signal.get('relative_strength', 1) * 100 * weights['relative_strength'] +
                signal.get('score', 0) * weights['trend_slope'] +
                100 * weights['volume_expansion']  # Simplified
            )
            signal['rank_score'] = score
        
        # Sort by rank score
        return sorted(signals, key=lambda x: x['rank_score'], reverse=True)
    
    def select_signals(self, ranked_signals: List[Dict]) -> List[Dict]:
        """Select signals based on capital allocation."""
        if not ranked_signals:
            return []
        
        allocation = self.config['capital_allocation']
        total_value = self.get_total_value()
        
        selected = []
        allocated_by_type = {
            'short_term': 0,
            'mid_term': 0,
            'long_term': 0
        }
        
        for signal in ranked_signals:
            strategy_type = signal['type']
            max_allocation = total_value * allocation[strategy_type]
            
            position_value = signal['entry_price'] * signal['position_size']
            
            if allocated_by_type[strategy_type] + position_value <= max_allocation:
                selected.append(signal)
                allocated_by_type[strategy_type] += position_value
        
        return selected
    
    def add_position(self, symbol: str, entry_price: float, shares: int,
                    strategy_type: str, stop_loss: float, take_profit: float):
        """Add new position to portfolio."""
        position_value = entry_price * shares
        
        if position_value > self.cash:
            logger.warning(f"Insufficient cash for {symbol}")
            return False
        
        self.cash -= position_value
        
        self.positions[symbol] = {
            'symbol': symbol,
            'entry_price': entry_price,
            'current_price': entry_price,
            'shares': shares,
            'entry_value': position_value,
            'current_value': position_value,
            'strategy_type': strategy_type,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'entry_date': datetime.now(),
            'pnl': 0,
            'pnl_pct': 0
        }
        
        logger.info(f"✅ Pozisyon açıldı: {symbol} - {shares} adet @ ₺{entry_price:.2f}")
        return True
    
    def update_position(self, symbol: str, current_price: float):
        """Update position with current price."""
        if symbol not in self.positions:
            return
        
        pos = self.positions[symbol]
        pos['current_price'] = current_price
        pos['current_value'] = current_price * pos['shares']
        pos['pnl'] = pos['current_value'] - pos['entry_value']
        pos['pnl_pct'] = (current_price / pos['entry_price'] - 1) * 100
    
    def close_position(self, symbol: str, exit_price: float, reason: str):
        """Close position."""
        if symbol not in self.positions:
            return
        
        pos = self.positions[symbol]
        exit_value = exit_price * pos['shares']
        pnl = exit_value - pos['entry_value']
        pnl_pct = (exit_price / pos['entry_price'] - 1) * 100
        
        self.cash += exit_value
        
        # Record trade
        self.closed_trades.append({
            'symbol': symbol,
            'entry_price': pos['entry_price'],
            'exit_price': exit_price,
            'shares': pos['shares'],
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'strategy_type': pos['strategy_type'],
            'exit_reason': reason,
            'entry_date': pos['entry_date'],
            'exit_date': datetime.now()
        })
        
        del self.positions[symbol]
        
        emoji = "🟢" if pnl > 0 else "🔴"
        logger.info(f"{emoji} Pozisyon kapatıldı: {symbol} @ ₺{exit_price:.2f} | PnL: {pnl_pct:+.1f}% | Sebep: {reason}")
