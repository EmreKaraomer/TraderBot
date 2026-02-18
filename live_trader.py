import logging
import asyncio
from datetime import datetime, time
from typing import List, Dict
import pandas as pd

logger = logging.getLogger(__name__)


class LiveTrader:
    """
    Live trading engine.
    Automatically scans market, sends signals, manages portfolio.
    """
    
    def __init__(self, trading_system, telegram_bot):
        self.trading_system = trading_system
        self.telegram_bot = telegram_bot
        self.is_running = False
        self.last_scan_date = None
        
    async def start(self):
        """Start live trading loop."""
        logger.info("🚀 Canlı trading başlatılıyor...")
        self.is_running = True
        
        # İlk tarama
        await self.market_scan()
        
        # Ana loop
        while self.is_running:
            await self._trading_loop()
            await asyncio.sleep(300)  # 5 dakikada bir kontrol
    
    async def _trading_loop(self):
        """Main trading loop."""
        now = datetime.now()
        current_date = now.strftime('%Y-%m-%d')
        
        # Piyasa saatleri kontrolü (09:30 - 18:00)
        if not self._is_market_hours(now):
            return
        
        # Bugün tarama yapıldı mı?
        if self.last_scan_date == current_date:
            # Sadece portföy güncelle
            await self._update_portfolio()
        else:
            # Yeni gün - tam tarama yap
            await self.market_scan()
            self.last_scan_date = current_date
    
    async def market_scan(self):
        """Full market scan for signals."""
        logger.info("📊 Piyasa taranıyor...")
        
        try:
            # Piyasa taraması yap
            signals = self.trading_system.scan_market()
            
            if signals:
                logger.info(f"✅ {len(signals)} yeni sinyal bulundu!")
                
                # Her sinyal için işlem yap
                for signal in signals:
                    # Telegram bildirimi gönder
                    await self.telegram_bot.send_signal_alert(signal)
                    
                    # Portföye ekle
                    self._execute_buy(signal)
                    
                    await asyncio.sleep(1)  # Rate limiting
            else:
                logger.info("📭 Yeni sinyal bulunamadı")
            
            # Portföy kontrolü
            await self._update_portfolio()
            
        except Exception as e:
            logger.error(f"Tarama hatası: {e}", exc_info=True)
    
    async def _update_portfolio(self):
        """Update portfolio and check exit conditions."""
        portfolio = self.trading_system.portfolio_engine
        
        if not portfolio or not portfolio.positions:
            return
        
        logger.info(f"📊 Portföy güncelleniyor ({len(portfolio.positions)} pozisyon)...")
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        for symbol in list(portfolio.positions.keys()):
            try:
                # Güncel fiyatı al
                df = self.trading_system.data_loader.get_ohlcv(symbol)
                if today not in df.index:
                    continue
                
                current_price = df.loc[today, 'close']
                
                # Pozisyonu güncelle
                portfolio.update_position(symbol, current_price)
                
                # Çıkış koşullarını kontrol et
                position = portfolio.positions[symbol]
                should_exit, reason = self.trading_system.technical_engine.check_exit(
                    symbol, today, position
                )
                
                if should_exit:
                    # SATIM SİNYALİ!
                    await self._execute_sell(symbol, current_price, reason, position)
                
            except Exception as e:
                logger.error(f"Pozisyon güncelleme hatası ({symbol}): {e}")
    
    def _execute_buy(self, signal: Dict):
        """Execute buy order and add to portfolio."""
        try:
            portfolio = self.trading_system.portfolio_engine
            
            # Pozisyonu portföye ekle
            success = portfolio.add_position(
                symbol=signal['symbol'],
                entry_price=signal['entry_price'],
                shares=signal['position_size'],
                strategy_type=signal['type'],
                stop_loss=signal['stop_loss'],
                take_profit=signal['take_profit']
            )
            
            if success:
                logger.info(f"✅ ALIM: {signal['symbol']} @ ₺{signal['entry_price']:.2f}")
            else:
                logger.warning(f"⚠️ ALIM başarısız: {signal['symbol']}")
                
        except Exception as e:
            logger.error(f"Alım hatası: {e}")
    
    async def _execute_sell(self, symbol: str, exit_price: float, 
                           reason: str, position: Dict):
        """Execute sell order and send notification."""
        try:
            portfolio = self.trading_system.portfolio_engine
            
            # Pozisyonu kapat
            portfolio.close_position(symbol, exit_price, reason)
            
            # Kar/zarar hesapla
            pnl = exit_price - position['entry_price']
            pnl_pct = (pnl / position['entry_price']) * 100
            
            # Satış bildirimi gönder
            await self._send_sell_alert(symbol, position, exit_price, pnl_pct, reason)
            
            logger.info(f"✅ SATIM: {symbol} @ ₺{exit_price:.2f} | PnL: {pnl_pct:+.1f}%")
            
        except Exception as e:
            logger.error(f"Satış hatası: {e}")
    
    async def _send_sell_alert(self, symbol: str, position: Dict, 
                               exit_price: float, pnl_pct: float, reason: str):
        """Send sell alert to Telegram."""
        emoji = "🟢" if pnl_pct > 0 else "🔴"
        
        reason_tr = {
            'STOP_LOSS': 'Stop Loss',
            'TAKE_PROFIT': 'Hedef Tuttu',
            'RSI_OVERBOUGHT': 'RSI Aşırı Alım',
            'EMA20_BREAKDOWN': 'EMA20 Kırıldı',
            'EMA50_BREAKDOWN': 'EMA50 Kırıldı',
            'EMA100_BREAKDOWN': 'EMA100 Kırıldı',
            'BEARISH_DIVERGENCE': 'Düşüş Uyumsuzluğu',
            'RSI_EXTREME': 'RSI Aşırı Yüksek'
        }.get(reason, reason)
        
        message = f"""
{emoji} *SATIM SİNYALİ* {emoji}

📊 *Sembol:* `{symbol}`
💰 *Satış Fiyatı:* ₺{exit_price:.2f}
📈 *Alış Fiyatı:* ₺{position['entry_price']:.2f}

{'📈 *KAR:*' if pnl_pct > 0 else '📉 *ZARAR:*'} {pnl_pct:+.1f}%
💵 *P&L:* ₺{(exit_price - position['entry_price']) * position['shares']:+,.2f}

🎯 *Sebep:* {reason_tr}
⏱ *Vade:* {position['strategy_type'].replace('_', ' ').title()}
"""
        
        for admin_id in self.telegram_bot.admin_ids:
            try:
                await self.telegram_bot.application.bot.send_message(
                    chat_id=admin_id,
                    text=message,
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Satış bildirimi hatası: {e}")
    
    def _is_market_hours(self, now: datetime) -> bool:
        """Check if market is open."""
        # Hafta sonu kontrolü
        if now.weekday() >= 5:  # 5=Cumartesi, 6=Pazar
            return False
        
        # Saat kontrolü (09:30 - 18:00)
        market_open = time(9, 30)
        market_close = time(18, 0)
        
        return market_open <= now.time() <= market_close
    
    def stop(self):
        """Stop live trading."""
        logger.info("⏹️ Canlı trading durduruluyor...")
        self.is_running = False
