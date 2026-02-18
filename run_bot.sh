#!/bin/bash

echo "🦅 TraderKaraKartal Bot Başlatılıyor..."
echo ""

# Check if data exists
if [ ! -d "data/ohlcv" ]; then
    echo "📊 Veri bulunamadı - örnek veri oluşturuluyor..."
    python3 create_sample_data.py
    echo ""
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env dosyası bulunamadı!"
    echo "Lütfen .env.example dosyasını .env olarak kopyalayın ve düzenleyin."
    exit 1
fi

# Start bot
echo "🚀 Bot başlatılıyor..."
python3 bot.py
