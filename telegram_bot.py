import logging
from typing import Dict, List, Optional
import asyncio
from datetime import datetime
import os
from dotenv import load_dotenv

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)

import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Fix for matplotlib in background
import matplotlib.pyplot as plt
import io

logger = logging.getLogger(__name__)


class TradingTelegramBot:
    """
    Telegram bot interface for the trading system.
    Provides real-time signals, portfolio updates, and performance reports.
    """
    
    def __init__(self, trading_system, config: dict):
        load_dotenv()
        
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN not found in environment variables")
        
        self.trading_system = trading_system
        self.config = config
        
        # Admin user IDs
        admin_ids_str = os.getenv('TELEGRAM_ADMIN_IDS', '')
        self.admin_ids = [int(id.strip()) for id in admin_ids_str.split(',') if id.strip()]
        
        if not self.admin_ids:
            logger.warning("⚠️ TELEGRAM_ADMIN_IDS boş - tüm kullanıcılara erişim verilecek!")
        
        self.application = None
        
        logger.info(f"🤖 Bot token: {self.token[:20]}...")
        logger.info(f"👥 Admin IDs: {self.admin_ids}")
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        user_id = update.effective_user.id
        
        welcome_message = """
🦅 *TraderKaraKartal Bot'a Hoş Geldiniz!*

Bu bot BIST algoritmik ticaret sinyalleri sağlar.

*Komutlar:*
/signals - Aktif sinyaller
/portfolio - Portföy durumu
/performance - Performans raporu
/analyze [SEMBOL] - Hisse analizi
/help - Yardım

*Bildirimler:*
✅ Alım/Satım sinyalleri
📊 Günlük performans
⚠️ Risk uyarıları
"""
        
        await update.message.reply_text(
            welcome_message,
            parse_mode='Markdown'
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_message = """
📚 *TraderKaraKartal Bot Yardım*

*Ana Komutlar:*

📊 `/signals` - Güncel alım sinyallerini gösterir
💼 `/portfolio` - Portföy durumunuzu gösterir
📈 `/performance` - Performans metriklerini gösterir
🔍 `/analyze [SEMBOL]` - Belirli bir hisseyi analiz eder
🔄 `/scan` - Manuel piyasa taraması yapar

*🤖 Otomatik Özellikler:*
✅ Sürekli piyasa taraması
📨 Alım sinyali → Otomatik bildirim + Portföye ekleme
📨 Satım sinyali → Otomatik bildirim + Portföyden çıkarma
⏰ 5 dakikada bir portföy kontrolü
📊 Günlük performans raporu

*Bildirim Tipleri:*
🟢 Kısa Vade (3-15 gün)
🟡 Orta Vade (1-3 ay)
🔵 Uzun Vade (3-12 ay)

*Destek:*
Sorularınız için: @emrekaraomer
"""
        
        await update.message.reply_text(
            help_message,
            parse_mode='Markdown'
        )
    
    async def get_signals(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get current trading signals."""
        if not self._is_authorized(update.effective_user.id):
            await update.message.reply_text("⛔ Yetkiniz yok!")
            return
        
        await update.message.reply_text("🔍 Sinyaller taranıyor...")
        
        try:
            # Get current signals from trading system
            signals = self.trading_system.get_current_signals()
            
            if not signals:
                await update.message.reply_text("📭 Şu anda aktif sinyal yok.")
                return
            
            # Format signals by strategy type
            message = "📊 *Aktif Sinyaller*\n\n"
            
            for strategy_type in ['short_term', 'mid_term', 'long_term']:
                strategy_signals = [s for s in signals if s['type'] == strategy_type]
                
                if strategy_signals:
                    type_name = {
                        'short_term': '🟢 Kısa Vade',
                        'mid_term': '🟡 Orta Vade',
                        'long_term': '🔵 Uzun Vade'
                    }[strategy_type]
                    
                    message += f"\n*{type_name}*\n"
                    
                    for signal in strategy_signals[:5]:  # Top 5
                        message += (
                            f"├ `{signal['symbol']}`\n"
                            f"│  Fiyat: ₺{signal['price']:.2f}\n"
                            f"│  Skor: {signal['score']:.1f}/100\n"
                            f"│  Stop: ₺{signal['stop_loss']:.2f}\n"
                            f"│  Hedef: ₺{signal['take_profit']:.2f}\n"
                            f"└─────────\n"
                        )
            
            # Add keyboard for actions
            keyboard = [
                [
                    InlineKeyboardButton("🔄 Yenile", callback_data="refresh_signals"),
                    InlineKeyboardButton("📈 Detay", callback_data="signal_details")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                message,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error getting signals: {e}")
            await update.message.reply_text(f"❌ Hata: {str(e)}")
    
    async def get_portfolio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get current portfolio status."""
        if not self._is_authorized(update.effective_user.id):
            await update.message.reply_text("⛔ Yetkiniz yok!")
            return
        
        try:
            portfolio = self.trading_system.get_portfolio_status()
            
            message = f"""
📊 *Portföy Durumu*

💰 *Toplam Değer:* ₺{portfolio['total_value']:,.2f}
💵 *Nakit:* ₺{portfolio['cash']:,.2f}
📈 *Yatırım:* ₺{portfolio['invested']:,.2f}

📊 *Pozisyonlar:* {portfolio['position_count']}
🎯 *Karlı:* {portfolio['winning_positions']} | 📉 *Zararlı:* {portfolio['losing_positions']}

📈 *Günlük Getiri:* {portfolio['daily_return']:.2%}
📊 *Toplam Getiri:* {portfolio['total_return']:.2%}

*Açık Pozisyonlar:*
"""
            
            for pos in portfolio['positions'][:10]:  # Top 10
                pnl_emoji = "🟢" if pos['pnl_pct'] > 0 else "🔴"
                message += (
                    f"{pnl_emoji} `{pos['symbol']}` | "
                    f"{pos['shares']} adet | "
                    f"{pos['pnl_pct']:+.1f}%\n"
                )
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
            # Send portfolio chart
            await self._send_portfolio_chart(update, portfolio)
            
        except Exception as e:
            logger.error(f"Error getting portfolio: {e}")
            await update.message.reply_text(f"❌ Hata: {str(e)}")
    
    async def get_performance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get performance metrics."""
        if not self._is_authorized(update.effective_user.id):
            await update.message.reply_text("⛔ Yetkiniz yok!")
            return
        
        try:
            perf = self.trading_system.get_performance_metrics()
            
            message = f"""
📊 *Performans Raporu*

📈 *CAGR:* {perf['cagr']:.2%}
📉 *Max Drawdown:* {perf['max_drawdown']:.2%}
⚡ *Sharpe Ratio:* {perf['sharpe_ratio']:.2f}
🎯 *Sortino Ratio:* {perf['sortino_ratio']:.2f}

🎲 *Kazanma Oranı:* {perf['win_rate']:.1%}
💰 *Ortalama Kazanç:* {perf['avg_win']:.2%}
📉 *Ortalama Kayıp:* {perf['avg_loss']:.2%}
🔢 *Beklenen Değer:* {perf['expectancy']:.2%}

📊 *İşlem Sayısı:* {perf['total_trades']}
✅ *Kazanan:* {perf['winning_trades']} | ❌ *Kaybeden:* {perf['losing_trades']}

📅 *Başlangıç:* {perf['start_date']}
📅 *Bitiş:* {perf['end_date']}
"""
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
            # Send equity curve
            await self._send_equity_curve(update, perf)
            
        except Exception as e:
            logger.error(f"Error getting performance: {e}")
            await update.message.reply_text(f"❌ Hata: {str(e)}")
    
    async def analyze_symbol(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Analyze specific symbol."""
        if not self._is_authorized(update.effective_user.id):
            await update.message.reply_text("⛔ Yetkiniz yok!")
            return
        
        if not context.args:
            await update.message.reply_text("❌ Kullanım: /analyze [SEMBOL]\nÖrnek: /analyze THYAO")
            return
        
        symbol = context.args[0].upper()
        
        try:
            analysis = self.trading_system.analyze_symbol(symbol)
            
            message = f"""
🔍 *{symbol} Analizi*

💰 *Fiyat:* ₺{analysis['current_price']:.2f}
📊 *Hacim:* {analysis['volume']:,.0f}

📈 *Teknik Skor:* {analysis['technical_score']:.1f}/100
📊 *Fundamental Skor:* {analysis['fundamental_score']:.1f}/100

*Göstergeler:*
• RSI: {analysis['rsi']:.1f}
• MACD: {'🟢' if analysis['macd_signal'] == 'BUY' else '🔴'}
• Trend: {analysis['trend']}

*Destek/Direnç:*
• Destek: ₺{analysis['support']:.2f}
• Direnç: ₺{analysis['resistance']:.2f}

*Strateji Uygunluğu:*
{'✅' if analysis['short_term_eligible'] else '❌'} Kısa Vade
{'✅' if analysis['mid_term_eligible'] else '❌'} Orta Vade
{'✅' if analysis['long_term_eligible'] else '❌'} Uzun Vade
"""
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
            # Send chart
            await self._send_symbol_chart(update, symbol, analysis)
            
        except Exception as e:
            logger.error(f"Error analyzing symbol: {e}")
            await update.message.reply_text(f"❌ Hata: {str(e)}")
    
    async def send_signal_alert(self, signal: Dict):
        """Send signal alert to all admin users."""
        if not os.getenv('SIGNAL_ALERTS', 'true').lower() == 'true':
            return
        
        emoji_map = {
            'short_term': '🟢',
            'mid_term': '🟡',
            'long_term': '🔵'
        }
        
        message = f"""
🚨 *YENİ SİNYAL* {emoji_map.get(signal['type'], '📊')}

📊 *Sembol:* `{signal['symbol']}`
⏱ *Vade:* {signal['type'].replace('_', ' ').title()}
💰 *Fiyat:* ₺{signal['entry_price']:.2f}

📈 *Skor:* {signal['score']:.1f}/100
🎯 *Hedef:* ₺{signal['take_profit']:.2f} ({signal['potential_gain']:.1%})
🛡 *Stop:* ₺{signal['stop_loss']:.2f} ({signal['risk']:.1%})

⚖️ *Risk/Ödül:* 1:{signal['risk_reward']:.1f}
📊 *Pozisyon:* {signal['position_size']} adet
"""
        
        for admin_id in self.admin_ids:
            try:
                await self.application.bot.send_message(
                    chat_id=admin_id,
                    text=message,
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Error sending alert to {admin_id}: {e}")
    
    async def send_daily_report(self):
        """Send daily performance report."""
        if not os.getenv('PERFORMANCE_REPORTS', 'true').lower() == 'true':
            return
        
        try:
            report = self.trading_system.get_daily_report()
            
            message = f"""
📊 *Günlük Rapor - {report['date']}*

💰 *Portföy Değeri:* ₺{report['portfolio_value']:,.2f}
📈 *Günlük Getiri:* {report['daily_return']:.2%}

🎯 *Yeni Sinyaller:* {report['new_signals']}
✅ *Girişler:* {report['entries']}
❌ *Çıkışlar:* {report['exits']}

📊 *Açık Pozisyonlar:* {report['open_positions']}
💵 *Nakit:* ₺{report['cash']:,.2f}

🏆 *En İyi Performans:*
{self._format_top_performers(report['top_performers'])}

📉 *En Kötü Performans:*
{self._format_top_performers(report['worst_performers'])}
"""
            
            for admin_id in self.admin_ids:
                try:
                    await self.application.bot.send_message(
                        chat_id=admin_id,
                        text=message,
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.error(f"Error sending daily report to {admin_id}: {e}")
                    
        except Exception as e:
            logger.error(f"Error generating daily report: {e}")
    
    def _is_authorized(self, user_id: int) -> bool:
        """Check if user is authorized."""
        # Eğer admin ID yoksa herkese izin ver (test için)
        if not self.admin_ids:
            return True
        return user_id in self.admin_ids
    
    def _format_top_performers(self, performers: List[Dict]) -> str:
        """Format top performers list."""
        if not performers:
            return "Yok"
        
        result = ""
        for p in performers[:3]:
            emoji = "🟢" if p['return'] > 0 else "🔴"
            result += f"{emoji} `{p['symbol']}` {p['return']:+.1%}\n"
        
        return result
    
    async def _send_portfolio_chart(self, update: Update, portfolio: Dict):
        """Send portfolio allocation chart."""
        try:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
            
            # Portfolio allocation pie chart
            if portfolio['positions']:
                symbols = [p['symbol'] for p in portfolio['positions'][:8]]
                values = [p['value'] for p in portfolio['positions'][:8]]
                ax1.pie(values, labels=symbols, autopct='%1.1f%%')
                ax1.set_title('Portföy Dağılımı')
            
            # P&L bar chart
            if portfolio['positions']:
                symbols = [p['symbol'] for p in portfolio['positions'][:8]]
                pnls = [p['pnl_pct'] for p in portfolio['positions'][:8]]
                colors = ['green' if x > 0 else 'red' for x in pnls]
                ax2.bar(symbols, pnls, color=colors)
                ax2.set_title('Kar/Zarar %')
                ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
                plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            # Save to buffer
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=150)
            buf.seek(0)
            plt.close()
            
            await update.message.reply_photo(photo=buf)
            
        except Exception as e:
            logger.error(f"Error sending chart: {e}")
    
    async def _send_equity_curve(self, update: Update, perf: Dict):
        """Send equity curve chart."""
        try:
            equity_curve = perf.get('equity_curve', [])
            
            if not equity_curve:
                return
            
            plt.figure(figsize=(12, 6))
            plt.plot(equity_curve, linewidth=2)
            plt.title('Sermaye Eğrisi', fontsize=14, fontweight='bold')
            plt.xlabel('Gün')
            plt.ylabel('Değer (₺)')
            plt.grid(True, alpha=0.3)
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=150)
            buf.seek(0)
            plt.close()
            
            await update.message.reply_photo(photo=buf)
            
        except Exception as e:
            logger.error(f"Error sending equity curve: {e}")
    
    async def _send_symbol_chart(self, update: Update, symbol: str, analysis: Dict):
        """Send symbol technical chart."""
        try:
            # Get OHLCV data
            df = self.trading_system.data_loader.get_ohlcv(symbol).tail(100)
            
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), 
                                          gridspec_kw={'height_ratios': [3, 1]})
            
            # Price chart
            ax1.plot(df.index, df['close'], label='Fiyat', linewidth=2)
            
            # Add EMAs if available
            tech_engine = self.trading_system.technical_engine
            indicators = tech_engine.calculate_indicators(symbol).tail(100)
            
            ax1.plot(indicators.index, indicators['ema20'], label='EMA20', alpha=0.7)
            ax1.plot(indicators.index, indicators['ema50'], label='EMA50', alpha=0.7)
            
            ax1.set_title(f'{symbol} - Teknik Analiz', fontsize=14, fontweight='bold')
            ax1.set_ylabel('Fiyat (₺)')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            
            # Volume chart
            ax2.bar(df.index, df['volume'], alpha=0.5)
            ax2.set_ylabel('Hacim')
            ax2.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=150)
            buf.seek(0)
            plt.close()
            
            await update.message.reply_photo(photo=buf)
            
        except Exception as e:
            logger.error(f"Error sending symbol chart: {e}")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks."""
        query = update.callback_query
        await query.answer()
        
        if query.data == "refresh_signals":
            await self.get_signals(update, context)
        elif query.data == "signal_details":
            await query.message.reply_text("📊 Detaylı analiz hazırlanıyor...")
    
    def run(self):
        """Run the bot."""
        logger.info("🔧 Application oluşturuluyor...")
        self.application = Application.builder().token(self.token).build()
        
        # Add handlers
        logger.info("📝 Handler'lar ekleniyor...")
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("signals", self.get_signals))
        self.application.add_handler(CommandHandler("portfolio", self.get_portfolio))
        self.application.add_handler(CommandHandler("performance", self.get_performance))
        self.application.add_handler(CommandHandler("analyze", self.analyze_symbol))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        
        logger.info("🚀 Bot polling başlatılıyor...")
        logger.info("💬 Telegram'dan /start yazın!")
        
        # Run with drop_pending_updates to ignore old messages
        self.application.run_polling(
            drop_pending_updates=True,
            allowed_updates=Update.ALL_TYPES
        )
