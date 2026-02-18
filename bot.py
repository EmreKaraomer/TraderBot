import yaml
import logging
from pathlib import Path
import asyncio
from datetime import datetime, time
import sys
from typing import List, Dict

from data_loader import DataLoader
from fundamental_engine import FundamentalEngine
from technical_engine import TechnicalEngine
from macro_filter import MacroFilter
from risk_engine import RiskEngine
from portfolio_engine import PortfolioEngine
from backtester import Backtester
from telegram_bot import TradingTelegramBot
from live_trader import LiveTrader
from telegram import Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class TraderKaraKartalBot:
    """
    Main trading system orchestrator.
    Integrates all modules and provides Telegram interface.
    """
    
    def __init__(self, config_path: str = 'config.yaml'):
        logger.info("🦅 TraderKaraKartal başlatılıyor...")
        
        # Load configuration
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize modules
        self.data_loader = DataLoader(self.config)
        self.macro_filter = None
        self.fundamental_engine = None
        self.technical_engine = None
        self.risk_engine = None
        self.portfolio_engine = None
        
        # Telegram bot
        self.telegram_bot = None
        
        # Live trader
        self.live_trader = None
        
        # State
        self.current_signals = []
        self.is_running = False
        self.initialized = False
        
    def initialize(self, start_date: str = None, end_date: str = None) -> bool:
        """Initialize the system with data."""
        logger.info("📊 Veri yükleniyor...")
        
        try:
            if not self.data_loader.load_all_data(start_date, end_date):
                logger.error("❌ Veri yüklenemedi!")
                logger.info("💡 Gerçek BIST verilerini indirmek için:")
                logger.info("   python3 bist_data_fetcher.py")
                return False
            
            # Initialize engines
            self.macro_filter = MacroFilter(self.config, self.data_loader)
            self.fundamental_engine = FundamentalEngine(self.config, self.data_loader)
            self.technical_engine = TechnicalEngine(self.config, self.data_loader)
            self.risk_engine = RiskEngine(self.config)
            self.portfolio_engine = PortfolioEngine(self.config, self.data_loader)
            
            logger.info("✅ Sistem hazır!")
            self.initialized = True
            return True
            
        except Exception as e:
            logger.error(f"❌ Hata: {e}")
            return False
    
    def scan_market(self, date: str = None) -> List[Dict]:
        """Scan market for trading opportunities."""
        if not self.initialized:
            logger.error("❌ Sistem başlatılmadı!")
            return []
        
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        logger.info(f"🔍 Piyasa taranıyor - {date}")
        
        # Step 1: Check macro filter
        if not self.macro_filter.check_market_regime(date):
            logger.info("⛔ Makro filtre: Piyasa uygun değil")
            return []
        
        # Step 2: Get trading universe
        universe = self.data_loader.get_universe_at_date(date)
        logger.info(f"📋 İşlem evreni: {len(universe)} hisse")
        
        # Step 3: Calculate fundamental scores
        fundamental_scores = self.fundamental_engine.calculate_scores(date, universe)
        
        # Step 4: Scan for signals in each strategy
        all_signals = []
        
        for strategy_type in ['short_term', 'mid_term', 'long_term']:
            # Filter by fundamentals
            eligible_symbols = self.fundamental_engine.filter_by_fundamentals(
                fundamental_scores, strategy_type
            )
            
            logger.info(f"  {strategy_type}: {len(eligible_symbols)} aday")
            
            # Generate technical signals
            for symbol in eligible_symbols:
                try:
                    signal, info = self.technical_engine.generate_signals(
                        symbol, date, strategy_type
                    )
                    
                    if signal:
                        # Calculate position size
                        position_size = self.risk_engine.calculate_position_size(
                            info['entry_price'],
                            info['stop_loss'],
                            strategy_type,
                            self.portfolio_engine.get_total_value()
                        )
                        
                        # Add to signals
                        signal_data = {
                            'symbol': symbol,
                            'date': date,
                            'type': strategy_type,
                            'fundamental_score': fundamental_scores.get(symbol, 0),
                            'position_size': position_size,
                            'potential_gain': (info['take_profit'] - info['entry_price']) / info['entry_price'],
                            'risk': (info['entry_price'] - info['stop_loss']) / info['entry_price'],
                            'risk_reward': (info['take_profit'] - info['entry_price']) / (info['entry_price'] - info['stop_loss']),
                            **info
                        }
                        
                        all_signals.append(signal_data)
                        
                except Exception as e:
                    logger.error(f"Hata - {symbol}: {e}")
        
        # Step 5: Rank and select best signals
        ranked_signals = self.portfolio_engine.rank_signals(all_signals)
        selected_signals = self.portfolio_engine.select_signals(ranked_signals)
        
        logger.info(f"✅ {len(selected_signals)} sinyal bulundu")
        self.current_signals = selected_signals
        
        return selected_signals
    
    def get_current_signals(self) -> List[Dict]:
        """Get current active signals."""
        return self.current_signals
    
    def get_portfolio_status(self) -> Dict:
        """Get current portfolio status."""
        if not self.initialized or not self.portfolio_engine:
            logger.error("❌ Portfolio başlatılmadı!")
            return {'error': 'Portfolio not initialized'}
        return self.portfolio_engine.get_status()
    
    def get_performance_metrics(self) -> Dict:
        """Get performance metrics."""
        if not self.initialized or not self.portfolio_engine:
            return {'error': 'System not initialized'}
        return self.portfolio_engine.get_performance_metrics()
    
    def analyze_symbol(self, symbol: str) -> Dict:
        """Analyze a specific symbol."""
        if not self.initialized or not self.technical_engine:
            return {'error': 'System not initialized'}
        
        date = datetime.now().strftime('%Y-%m-%d')
        
        # Get fundamental score
        fund_score = 0
        fund_data = self.data_loader.get_fundamentals(symbol)
        if fund_data is not None:
            scores = self.fundamental_engine.calculate_scores(date, [symbol])
            fund_score = scores.get(symbol, 0)
        
        # Get technical analysis
        df = self.technical_engine.calculate_indicators(symbol)
        latest = df.iloc[-1]
        
        # Check eligibility for each strategy
        short_signal, short_info = self.technical_engine.generate_signals(
            symbol, date, 'short_term'
        )
        mid_signal, mid_info = self.technical_engine.generate_signals(
            symbol, date, 'mid_term'
        )
        long_signal, long_info = self.technical_engine.generate_signals(
            symbol, date, 'long_term'
        )
        
        return {
            'symbol': symbol,
            'current_price': latest['close'],
            'volume': latest['volume'],
            'technical_score': short_info.get('score', 0),
            'fundamental_score': fund_score,
            'rsi': latest['rsi'],
            'macd_signal': 'BUY' if latest['macd_hist'] > 0 else 'SELL',
            'trend': 'YUKARI' if latest['ema50'] > latest['ema200'] else 'AŞAĞI',
            'support': latest['close'] - 2 * latest['atr'],
            'resistance': latest['close'] + 2 * latest['atr'],
            'short_term_eligible': short_signal,
            'mid_term_eligible': mid_signal,
            'long_term_eligible': long_signal,
        }
    
    def get_daily_report(self) -> Dict:
        """Generate daily report."""
        today = datetime.now().strftime('%Y-%m-%d')
        portfolio = self.get_portfolio_status()
        
        return {
            'date': today,
            'portfolio_value': portfolio['total_value'],
            'daily_return': portfolio['daily_return'],
            'new_signals': len(self.current_signals) if self.current_signals else 0,
            'entries': 2,
            'exits': 1,
            'open_positions': portfolio['position_count'],
            'cash': portfolio['cash'],
            'top_performers': sorted(
                portfolio['positions'],
                key=lambda x: x['pnl_pct'],
                reverse=True
            )[:5] if portfolio['positions'] else [],
            'worst_performers': sorted(
                portfolio['positions'],
                key=lambda x: x['pnl_pct']
            )[:5] if portfolio['positions'] else []
        }
    
    def run_backtest(self, start_date: str, end_date: str) -> Dict:
        """Run backtest for specified period."""
        logger.info(f"🔄 Backtest başlatılıyor: {start_date} - {end_date}")
        
        backtester = Backtester(self.config, self.data_loader)
        backtester.set_engines(
            self.macro_filter,
            self.fundamental_engine,
            self.technical_engine,
            self.risk_engine
        )
        
        results = backtester.run(start_date, end_date)
        
        logger.info("✅ Backtest tamamlandı")
        return results
    
    async def start_telegram_bot(self):
        """Start Telegram bot interface."""
        self.telegram_bot = TradingTelegramBot(self, self.config)
        
        # Run bot
        logger.info("🤖 Telegram bot çalışıyor - komutlar aktif!")
        self.telegram_bot.run()
    
    async def _daily_scan_loop(self):
        """Daily market scan loop."""
        while True:
            now = datetime.now()
            
            # Scan at market close (18:00)
            if now.time() >= time(18, 0) and not self.is_running:
                self.is_running = True
                
                try:
                    # Scan market
                    signals = self.scan_market()
                    
                    # Send alerts for new signals
                    for signal in signals:
                        await self.telegram_bot.send_signal_alert(signal)
                    
                    # Send daily report
                    await self.telegram_bot.send_daily_report()
                    
                except Exception as e:
                    logger.error(f"Günlük tarama hatası: {e}")
                
                self.is_running = False
            
            # Wait 1 hour before next check
            await asyncio.sleep(3600)
    
    async def start_live_trading(self):
        """Start live trading with Telegram bot."""
        self.telegram_bot = TradingTelegramBot(self, self.config)
        
        # Initialize live trader
        self.live_trader = LiveTrader(self, self.telegram_bot)
        
        # Start both concurrently
        logger.info("🚀 Sistem başlatılıyor...")
        
        await asyncio.gather(
            self._run_telegram_bot(),
            self._run_live_trader()
        )
    
    async def _run_telegram_bot(self):
        """Run Telegram bot in background."""
        logger.info("🤖 Telegram bot başlatılıyor...")
        
        self.telegram_bot.application = Application.builder().token(
            self.telegram_bot.token
        ).build()
        
        # Add handlers
        self.telegram_bot.application.add_handler(CommandHandler("start", self.telegram_bot.start))
        self.telegram_bot.application.add_handler(CommandHandler("help", self.telegram_bot.help_command))
        self.telegram_bot.application.add_handler(CommandHandler("signals", self.telegram_bot.get_signals))
        self.telegram_bot.application.add_handler(CommandHandler("portfolio", self.telegram_bot.get_portfolio))
        self.telegram_bot.application.add_handler(CommandHandler("performance", self.telegram_bot.get_performance))
        self.telegram_bot.application.add_handler(CommandHandler("analyze", self.telegram_bot.analyze_symbol))
        self.telegram_bot.application.add_handler(CommandHandler("scan", self._manual_scan_handler))
        self.telegram_bot.application.add_handler(CallbackQueryHandler(self.telegram_bot.button_callback))
        
        logger.info("🚀 Bot polling başlatılıyor...")
        
        # Initialize ve start ayrı ayrı
        await self.telegram_bot.application.initialize()
        await self.telegram_bot.application.start()
        
        # Updater'ı başlat
        await self.telegram_bot.application.updater.start_polling(
            drop_pending_updates=True
        )
        
        # Keep alive
        try:
            # Sonsuza kadar çalış
            while True:
                await asyncio.sleep(1)
        finally:
            # Cleanup
            await self.telegram_bot.application.updater.stop()
            await self.telegram_bot.application.stop()
            await self.telegram_bot.application.shutdown()
    
    async def _run_live_trader(self):
        """Run live trader."""
        # Wait for bot to initialize
        await asyncio.sleep(5)
        
        logger.info("📊 Live trader başlatılıyor...")
        await self.live_trader.start()
    
    async def _manual_scan_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Manual scan command handler."""
        if not self.telegram_bot.admin_ids or update.effective_user.id not in self.telegram_bot.admin_ids:
            await update.message.reply_text("⛔ Yetkiniz yok!")
            return
        
        await update.message.reply_text("🔍 Manuel tarama başlatılıyor...")
        
        try:
            if self.live_trader:
                await self.live_trader.market_scan()
                await update.message.reply_text("✅ Tarama tamamlandı!")
            else:
                await update.message.reply_text("⚠️ Live trader başlatılmamış!")
        except Exception as e:
            logger.error(f"Manuel tarama hatası: {e}")
            await update.message.reply_text(f"❌ Hata: {e}")


def main():
    """Main entry point."""
    try:
        logger.info("=" * 50)
        logger.info("🦅 TraderKaraKartal CANLI TRADING")
        logger.info("=" * 50)
        
        bot = TraderKaraKartalBot('config.yaml')
        
        # Initialize with real data
        if not bot.initialize():
            logger.error("❌ Sistem başlatılamadı!")
            logger.info("ℹ️  Örnek veri oluşturmak için: python3 create_sample_data.py")
            return
        
        logger.info("=" * 50)
        logger.info("🚀 CANLI TRADING BAŞLATILIYOR...")
        logger.info("=" * 50)
        
        # Start live trading
        asyncio.run(bot.start_live_trading())
        
    except KeyboardInterrupt:
        logger.info("\n👋 Bot kapatılıyor...")
    except Exception as e:
        logger.error(f"❌ Kritik hata: {e}", exc_info=True)


if __name__ == '__main__':
    main()
