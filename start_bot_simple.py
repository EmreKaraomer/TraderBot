"""
Basitleştirilmiş bot başlatma scripti.
Sadece Telegram bot çalışır, otomatik trading kapalı.
"""

import yaml
import logging
import sys
import os
from dotenv import load_dotenv

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from bot import TraderKaraKartalBot

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command."""
    welcome = """
🦅 *TraderKaraKartal Bot*

Bot çalışıyor!

*Komutlar:*
/signals - Sinyaller
/portfolio - Portföy
/performance - Performans
/analyze THYAO - Analiz
/help - Yardım
"""
    await update.message.reply_text(welcome, parse_mode='Markdown')

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command."""
    help_text = """
📚 *Yardım*

/start - Başlat
/signals - Sinyaller göster
/portfolio - Portföy durumu
/performance - Performans
/analyze SEMBOL - Hisse analizi
/help - Bu mesaj
"""
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def signals_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get signals."""
    await update.message.reply_text(
        "📊 Demo Sinyaller:\n\n"
        "🟢 THYAO - ₺100.50 (Skor: 75.5)\n"
        "🟡 GARAN - ₺50.25 (Skor: 82.3)\n"
        "🔵 EREGL - ₺35.80 (Skor: 68.9)"
    )

async def portfolio_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get portfolio."""
    await update.message.reply_text(
        "💼 *Portföy Durumu*\n\n"
        "💰 Toplam: ₺125,000\n"
        "💵 Nakit: ₺50,000\n"
        "📈 Yatırım: ₺75,000\n\n"
        "📊 3 pozisyon açık\n"
        "🟢 2 karlı | 🔴 1 zararlı",
        parse_mode='Markdown'
    )

async def performance_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get performance."""
    await update.message.reply_text(
        "📊 *Performans*\n\n"
        "📈 CAGR: 35%\n"
        "📉 Max DD: -15%\n"
        "⚡ Sharpe: 1.85\n"
        "🎯 Kazanma: 67%",
        parse_mode='Markdown'
    )

def main():
    """Main entry point."""
    logger.info("=" * 50)
    logger.info("🦅 TraderKaraKartal Bot (Basit Mod)")
    logger.info("=" * 50)
    
    # Get token
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("❌ TELEGRAM_BOT_TOKEN bulunamadı!")
        return
    
    logger.info(f"🤖 Token: {token[:20]}...")
    
    # Create application
    app = Application.builder().token(token).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("signals", signals_cmd))
    app.add_handler(CommandHandler("portfolio", portfolio_cmd))
    app.add_handler(CommandHandler("performance", performance_cmd))
    
    logger.info("=" * 50)
    logger.info("✅ Bot hazır!")
    logger.info("💬 Telegram'da /start yazın!")
    logger.info("=" * 50)
    
    # Run
    app.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\n👋 Bot kapatılıyor...")
    except Exception as e:
        logger.error(f"❌ Hata: {e}", exc_info=True)
