import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import logging

# Logging ayarla
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# .env dosyasını yükle
load_dotenv()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start komutu."""
    await update.message.reply_text('✅ Bot çalışıyor! Token doğru.')
    logger.info(f"Mesaj alındı: {update.effective_user.id}")

async def test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Test komutu."""
    await update.message.reply_text('🎯 Test başarılı!')

def main():
    """Bot'u başlat."""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN bulunamadı!")
        return
    
    print(f"🤖 Token bulundu: {token[:10]}...")
    print("🚀 Bot başlatılıyor...")
    
    # Application oluştur
    application = Application.builder().token(token).build()
    
    # Komutları ekle
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("test", test))
    
    # Bot'u çalıştır
    print("✅ Bot çalışıyor - /start veya /test yazın!")
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()
