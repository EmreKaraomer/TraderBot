# 🦅 TraderKaraKartal - BIST Algoritmik Trading Botu

[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Telegram](https://img.shields.io/badge/Telegram-Bot-blue.svg)](https://telegram.org/)

**Borsa Istanbul için profesyonel, tam otomatik algoritmik ticaret sistemi.**

260+ gerçek BIST hissesi ile çalışan, Telegram üzerinden kontrol edilebilen, 3 farklı vade stratejisi ile otomatik alım-satım yapan akıllı trading botu.

![TraderKaraKartal](https://img.shields.io/badge/Status-Active-success)

---

## 📸 Ekran Görüntüleri

🔜 Telegram bot arayüzü ve performans grafikleri eklenecek...

---

## 🎯 Özellikler

### 📊 **Otomatik Piyasa Taraması**
- ✅ 260+ BIST hissesini gerçek zamanlı tarar
- ✅ 3 farklı vade stratejisi (Kısa/Orta/Uzun)
- ✅ Teknik + Fundamental analiz kombinasyonu
- ✅ Makro piyasa filtresi (BIST100 trend kontrolü)

### 🤖 **Tam Otomatik Trading**
- 📨 **Alım Sinyali** → Telegram bildirimi + Otomatik portföye ekleme
- 📨 **Satış Sinyali** → Telegram bildirimi + Otomatik satış
- ⏰ 5 dakikada bir portföy kontrolü
- 📊 Günlük performans raporu (saat 18:00)

### 📱 **Telegram Kontrolü**
- `/start` - Hoşgeldin mesajı
- `/signals` - Aktif sinyaller
- `/portfolio` - Canlı portföy durumu
- `/performance` - Performans metrikleri
- `/analyze THYAO` - Hisse analizi
- `/scan` - Manuel piyasa taraması

### 🎯 **Akıllı Strateji Sistemi**

#### 🟢 **Kısa Vade (3-15 gün)**
- EMA20/50 trend takibi
- RSI momentum (40'ın üstüne geçiş)
- MACD histogram pozitif
- Hacim konfirmasyonu
- 2 ATR stop loss

#### 🟡 **Orta Vade (1-3 ay)**
- EMA50/200 trend
- 60 günlük kırılım
- ADX > 20 (güçlü trend)
- Göreceli güç > 1.2
- 3 ATR stop loss

#### 🔵 **Uzun Vade (3-12 ay)**
- EMA100/200 trend
- 120 günlük konsolidasyon kırılımı
- RSI 55-65 arası (dengeli)
- ADX > 25
- 5 ATR stop loss

---

## 🚀 Kurulum

### 1️⃣ **Gereksinimleri Yükleyin**

```bash
cd /Users/emrekaraomer/Desktop/TraderKaraKartal_bot

# Python paketlerini yükle
pip3 install -r requirements.txt
```

**Gerekli Paketler:**
- pandas, numpy, scipy
- python-telegram-bot
- yfinance (BIST verileri için)
- matplotlib, seaborn (grafikler için)
- PyYAML, python-dotenv

---

### 2️⃣ **Telegram Bot Oluşturun**

1. Telegram'da **@BotFather** ile konuşun
2. `/newbot` yazın ve bot adını belirleyin
3. **Bot Token**'ını alın (örn: `8348472756:AAHHv8DXW...`)
4. Telegram **User ID**'nizi öğrenin (@userinfobot'tan)

---

### 3️⃣ **Environment Ayarları**

`.env` dosyasını düzenleyin:

```bash
# Telegram Bot Token (BotFather'dan aldığınız)
TELEGRAM_BOT_TOKEN=8348472756:AAHHv8DXWbFKkUMqB4ibRkcOyKV81fOSxAY

# Admin User IDs (virgülle ayırın)
TELEGRAM_ADMIN_IDS=1593084956

# Bildirimler
ENABLE_NOTIFICATIONS=true
SIGNAL_ALERTS=true
PERFORMANCE_REPORTS=true
```

---

### 4️⃣ **BIST Verilerini İndirin**

```bash
# TÜM BIST hisselerini indir (60-90 dakika sürer)
python3 bist_data_fetcher.py
```

**Terminal çıktısı:**

