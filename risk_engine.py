import logging
from typing import Dict

logger = logging.getLogger(__name__)


class RiskEngine:
    """
    Risk management engine.
    Calculates position sizes based on ATR and risk parameters.
    """
    
    def __init__(self, config: dict):
        self.config = config['risk']
        self.max_position_pct = self.config['max_position_pct'] / 100
        self.max_sector_pct = self.config['max_sector_pct'] / 100
        self.risk_per_trade = self.config['risk_per_trade']
    
    def calculate_position_size(self, entry_price: float, stop_loss: float,
                               strategy_type: str, portfolio_value: float) -> int:
        """
        Calculate position size based on ATR and risk parameters.
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            strategy_type: Strategy type (short_term, mid_term, long_term)
            portfolio_value: Total portfolio value
            
        Returns:
            Number of shares to buy
        """
        # Get risk percentage for strategy type
        risk_pct = self.risk_per_trade.get(strategy_type, 0.01)
        
        # Calculate risk amount in TL
        risk_amount = portfolio_value * risk_pct
        
        # Calculate risk per share
        risk_per_share = abs(entry_price - stop_loss)
        
        if risk_per_share == 0:
            return 0
        
        # Calculate position size
        position_size = int(risk_amount / risk_per_share)
        
        # Apply maximum position size constraint
        max_position_value = portfolio_value * self.max_position_pct
        max_shares = int(max_position_value / entry_price)
        
        position_size = min(position_size, max_shares)
        
        return max(0, position_size)
    
    def check_sector_limit(self, sector: str, sector_exposure: Dict[str, float],
                          new_position_value: float, portfolio_value: float) -> bool:
        """Check if adding position would exceed sector limit."""
        current_sector_value = sector_exposure.get(sector, 0)
        new_sector_value = current_sector_value + new_position_value
        
        sector_pct = new_sector_value / portfolio_value
        
        return sector_pct <= self.max_sector_pct
