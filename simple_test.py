import asyncio
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, ContextTypes
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Token'ı direkt buraya yazın (test için)
TOKEN = "8348472756:AAHHv8DXWbFKkUMqB4ibRkcOyKV81fOSxAY"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start komutu."""
    user = update.effective_user
    await update.message.reply_text(
        f'✅ Merhaba {user.first_name}!\n'
        f'Bot çalışıyor! User ID: {user.id}'
    )
    logger.info(f"Mesaj alındı: {user.id} - {user.username}")

async def test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Test komutu."""
    await update.message.reply_text('🎯 Test başarılı!')

async def signals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Signals komutu."""
    await update.message.reply_text(
        '📊 Demo Sinyaller:\n\n'
        '🟢 THYAO - ₺100.50\n'
        '🟡 GARAN - ₺50.25\n'
        '🔵 EREGL - ₺35.80'
    )

def main():
    """Bot'u başlat."""
    print("=" * 50)
    print(f"🤖 Token: {TOKEN[:20]}...")
    print("🚀 Bot başlatılıyor...")
    print("=" * 50)
    
    # Application oluştur
    application = Application.builder().token(TOKEN).build()
    
    # Komutları ekle
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("test", test))
    application.add_handler(CommandHandler("signals", signals))
    
    # Bot'u çalıştır
    print("✅ Bot çalışıyor!")
    print("💬 Telegram'da /start yazın!")
    print("=" * 50)
    
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()
