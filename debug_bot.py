import os
import sys
from dotenv import load_dotenv
import asyncio
from telegram import Bot
from telegram.error import TelegramError

async def test_token():
    """Token'ı test et."""
    load_dotenv()
    
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    print("=" * 50)
    print("🔍 Token Testi")
    print("=" * 50)
    print(f"Token: {token}")
    print()
    
    if not token:
        print("❌ Token bulunamadı!")
        return False
    
    try:
        bot = Bot(token=token)
        me = await bot.get_me()
        
        print("✅ Token geçerli!")
        print(f"Bot adı: {me.first_name}")
        print(f"Bot kullanıcı adı: @{me.username}")
        print(f"Bot ID: {me.id}")
        print()
        
        # Check updates
        updates = await bot.get_updates(limit=1)
        print(f"📬 Son güncellemeler: {len(updates)} adet")
        
        if updates:
            print(f"Son mesaj ID: {updates[0].update_id}")
        
        return True
        
    except TelegramError as e:
        print(f"❌ Telegram hatası: {e}")
        return False
    except Exception as e:
        print(f"❌ Hata: {e}")
        return False

if __name__ == '__main__':
    result = asyncio.run(test_token())
    
    if result:
        print()
        print("=" * 50)
        print("✅ Token çalışıyor!")
        print("Şimdi ana botu çalıştırabilirsiniz:")
        print("  python3 test_bot.py")
        print("=" * 50)
    else:
        print()
        print("=" * 50)
        print("❌ Token sorunu var!")
        print("1. Token'ı .env dosyasında kontrol edin")
        print("2. BotFather'dan yeni token alın")
        print("=" * 50)
