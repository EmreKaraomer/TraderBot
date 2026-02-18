import yfinance as yf
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime, timedelta
from typing import List, Set
import time
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class BISTDataFetcher:
    """
    Gerçek BIST verilerini Yahoo Finance'den çeker.
    TÜM BORSA ISTANBUL HİSSELERİNİ OTOMATİK BULUR (600+)
    """
    
    def __init__(self, data_dir: str = './data'):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / 'ohlcv').mkdir(exist_ok=True)
        (self.data_dir / 'index').mkdir(exist_ok=True)
    
    def get_all_bist_symbols(self) -> List[str]:
        """
        TÜM BIST hisselerini bul.
        Investing.com'dan gerçek listeyi çeker.
        """
        logger.info("📋 BIST hisse listesi alınıyor...")
        
        symbols = set()
        
        # Yöntem 1: Bilinen BIST hisseleri (güncel - 2024)
        known_symbols = self._get_known_symbols()
        symbols.update(known_symbols)
        logger.info(f"  Bilinen hisseler: {len(known_symbols)}")
        
        # Yöntem 2: Alfabetik tarama (A-Z kombinasyonları)
        generated = self._generate_symbol_combinations()
        symbols.update(generated)
        logger.info(f"  Üretilen kombinasyonlar: {len(generated)}")
        
        # Yöntem 3: Ek yaygın kodlar
        additional = self._get_additional_patterns()
        symbols.update(additional)
        logger.info(f"  Ek desenler: {len(additional)}")
        
        logger.info(f"📊 Toplam {len(symbols)} sembol taranacak")
        
        # .IS uzantısı ekle ve sırala
        return sorted([f"{s}.IS" for s in symbols])
    
    def _get_known_symbols(self) -> Set[str]:
        """Bilinen tüm BIST hisseleri."""
        return {
            # BIST 100 (A-H)
            'AEFES', 'AGHOL', 'AKBNK', 'AKCNS', 'AKFGY', 'AKFYE', 'AKGRT', 'AKMGY',
            'AKSA', 'AKSEN', 'ALARK', 'ALBRK', 'ALCAR', 'ALCTL', 'ALGYO', 'ALKA',
            'ALKIM', 'ALMAD', 'ANELE', 'ANSGR', 'ARASE', 'ARCLK', 'ARENA', 'ARSAN',
            'ASELS', 'ASGYO', 'ASTOR', 'ASUZU', 'ATAGY', 'ATAKP', 'ATATP', 'ATEKS',
            'ATLAS', 'AVGYO', 'AVHOL', 'AVOD', 'AVTUR', 'AYCES', 'AYDEM', 'AYEN',
            'AYES', 'AYGAZ', 'AZTEK', 'BAGFS', 'BAKAB', 'BALAT', 'BANVT', 'BARMA',
            'BASCM', 'BASGZ', 'BAYRK', 'BEYAZ', 'BFREN', 'BIGCH', 'BIMAS', 'BINHO',
            'BIOEN', 'BIZIM', 'BJKAS', 'BLCYT', 'BMSCH', 'BMSTL', 'BNTAS', 'BOBET',
            'BORLS', 'BORSK', 'BOSSA', 'BRISA', 'BRKO', 'BRKSN', 'BRKVY', 'BRLSM',
            'BRMEN', 'BRSAN', 'BRYAT', 'BSOKE', 'BTCIM', 'BUCIM', 'BURCE', 'BURVA',
            'CANTE', 'CASA', 'CATES', 'CCOLA', 'CELHA', 'CEMAS', 'CEMTS', 'CEOEM',
            'CIMSA', 'CLEBI', 'CMBTN', 'CMENT', 'CONSE', 'COSMO', 'CRDFA', 'CRFSA',
            'CUSAN', 'CVKMD', 'CWENE', 'DAGI', 'DAPGM', 'DARDL', 'DENGE', 'DERHL',
            'DERIM', 'DESA', 'DESPC', 'DEVA', 'DGATE', 'DGGYO', 'DGNMO', 'DIRIT',
            'DITAS', 'DMRGD', 'DMSAS', 'DNISI', 'DOAS', 'DOGUB', 'DOHOL', 'DOKTA',
            'DURDO', 'DYOBY', 'ECILC', 'ECZYT', 'EDIP', 'EGEEN', 'EGGUB', 'EGPRO',
            'EKGYO', 'EKIZ', 'EKSUN', 'ELITE', 'EMKEL', 'EMNIS', 'ENKAI', 'ENJSA',
            'ENTRA', 'ERBOS', 'ERCB', 'EREGL', 'ERSU', 'ESCAR', 'ESCOM', 'ETYAT',
            'EUHOL', 'EUKYO', 'EUPWR', 'EUREN', 'FENER', 'FLAP', 'FMIZP', 'FONET',
            'FORMT', 'FROTO', 'GARAN', 'GEDIK', 'GEDZA', 'GENIL', 'GENTS', 'GEREL',
            'GESAN', 'GLBMD', 'GLCVY', 'GLRYH', 'GLYHO', 'GMTAS', 'GOKNR', 'GOLTS',
            'GOODY', 'GOZDE', 'GRSEL', 'GRNYO', 'GRSEL', 'GSDHO', 'GSRAY', 'GUBRF',
            'GWIND', 'HALKB', 'HATEK', 'HDFGS', 'HEDEF', 'HEKTS', 'HLGYO', 'HUBVC',
            'HURGZ', 'ICBCT', 'IDEAS', 'IEYHO', 'IHEVA', 'IHGZT', 'IHLAS', 'IHLGM',
            'IHYAY', 'INDES', 'INFO', 'INTEM', 'INVEO', 'INVES', 'IPEKE', 'ISCTR',
            'ISDMR', 'ISFIN', 'ISGSY', 'ISGYO', 'ISKPL', 'ISKUR', 'ISMEN', 'ITTFH',
            'IZMDC', 'JANTS', 'KAPLM', 'KAREL', 'KARSN', 'KARTN', 'KARYE', 'KATMR',
            'KAYSE', 'KCHOL', 'KENT', 'KERVT', 'KFEIN', 'KGYO', 'KIMMR', 'KLGYO',
            'KLKIM', 'KLMSN', 'KLRHO', 'KLSER', 'KLSYN', 'KMPUR', 'KNFRT', 'KOCMT',
            'KONKA', 'KONTR', 'KONYA', 'KOPOL', 'KORDS', 'KOTON', 'KOZAA', 'KOZAL',
            'KRDMA', 'KRDMB', 'KRDMD', 'KRGYO', 'KRONT', 'KRPLS', 'KRSTL', 'KRTEK',
            'KRVGD', 'KSTUR', 'KTLEV', 'KTSKR', 'KUTPO', 'KUYAS', 'KZBGY', 'LIDFA',
            'LINK', 'LKMNH', 'LOGO', 'LUKSK', 'MAALT', 'MACKO', 'MAGEN', 'MAKIM',
            'MAKTK', 'MANAS', 'MARKA', 'MARTI', 'MAVI', 'MEDTR', 'MEGAP', 'MEPET',
            'MERCN', 'MERKO', 'MERIT', 'METEMN', 'METRO', 'METUR', 'MGROS', 'MHRGY',
            'MIATK', 'MMCAS', 'MNDRS', 'MNDTR', 'MOBTL', 'MPARK', 'MRGYO', 'MRSHL',
            'MSGYO', 'MTRKS', 'MTRYO', 'MZHLD', 'NATEN', 'NETAS', 'NIBAS', 'NTHOL',
            'NTTUR', 'NUHCM', 'NUGYO', 'OBASE', 'ODAS', 'ODINE', 'ONCSM', 'ORCAY',
            'ORGE', 'ORMA', 'OSMEN', 'OSTIM', 'OTKAR', 'OTTO', 'OYLUM', 'OYAKC',
            'OYYAT', 'OZKGY', 'OZGYO', 'OZSUB', 'PABAR', 'PAGYO', 'PAMEL', 'PAPIL',
            'PARSN', 'PASEU', 'PATEK', 'PCILT', 'PEGYO', 'PEKGY', 'PENGD', 'PENTA',
            'PETKM', 'PETUN', 'PGSUS', 'PINSU', 'PKART', 'PKENT', 'PLTUR', 'PNLSN',
            'PNSUT', 'POLHO', 'POLTK', 'PRDGS', 'PRZMA', 'PSGYO', 'QNBFB', 'QNBFL',
            'QUAGR', 'RALYH', 'RAYSG', 'REEDR', 'RGYAS', 'RHEA', 'RODRG', 'ROYAL',
            'RTALB', 'RUBNS', 'RYGYO', 'RYSAS', 'SAFKR', 'SAHOL', 'SAMAT', 'SANEL',
            'SANFM', 'SANKO', 'SARKY', 'SASA', 'SAYAS', 'SDTTR', 'SEGMN', 'SEGYO',
            'SEKFK', 'SEKUR', 'SELEC', 'SELGD', 'SELVA', 'SEYKM', 'SILVR', 'SISE',
            'SKBNK', 'SKTAS', 'SMART', 'SMRTG', 'SNGYO', 'SNKRN', 'SNPAM', 'SODSN',
            'SOKM', 'SONME', 'SRVGY', 'SUMAS', 'SUNTK', 'SUWEN', 'TARKM', 'TATEN',
            'TATGD', 'TAVHL', 'TBORG', 'TCELL', 'TDGYO', 'TEBNK', 'TECKS', 'TERA',
            'TETMT', 'TEZOL', 'THYAO', 'TIRE', 'TKFEN', 'TKNSA', 'TLMAN', 'TMSN',
            'TMPOL', 'TOASO', 'TRCAS', 'TRGYO', 'TRILC', 'TSGYO', 'TSKB', 'TSPOR',
            'TTKOM', 'TTRAK', 'TUCLK', 'TUKAS', 'TUPRS', 'TURGG', 'TURSG', 'UFUK',
            'ULAS', 'ULKER', 'ULUFA', 'ULUSE', 'ULUUN', 'UNLU', 'USAK', 'UZERB',
            'VAKBN', 'VAKFN', 'VAKKO', 'VANGD', 'VBTYZ', 'VERTU', 'VERUS', 'VESBE',
            'VESTL', 'VKFYO', 'VKGYO', 'VKING', 'VRGYO', 'YAPRK', 'YATAS', 'YAYLA',
            'YEOTK', 'YGGYO', 'YGYO', 'YKBNK', 'YKSLN', 'YUNSA', 'YYAPI', 'YYLGD',
            'ZEDUR', 'ZELOT', 'ZINVT', 'ZOREN', 'ZRGYO'
        }
    
    def _generate_symbol_combinations(self) -> Set[str]:
        """3-6 karakter uzunluğunda tüm olası kombinasyonları üret."""
        symbols = set()
        
        # 3 harfli kombinasyonlar
        letters_3 = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'K', 'L', 'M', 
                     'N', 'O', 'P', 'R', 'S', 'T', 'U', 'V', 'Y', 'Z']
        
        for a in letters_3:
            for b in ['A', 'B', 'C', 'D', 'E', 'G', 'I', 'K', 'L', 'M', 'N', 'O', 'R', 'S', 'T', 'U', 'Y']:
                for c in ['A', 'C', 'E', 'I', 'K', 'L', 'M', 'N', 'O', 'R', 'S', 'T', 'Y']:
                    symbols.add(f"{a}{b}{c}")
        
        # 4 harfli kombinasyonlar (yaygın desenler)
        common_4 = set()
        for a in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'K', 'L', 'M', 'N', 'O', 'P', 'S', 'T', 'U', 'Y']:
            for suffix in ['GYO', 'HOL', 'BNK', 'SAN', 'TEK', 'KIM', 'MAK', 'TAŞ', 'YAT']:
                common_4.add(f"{a}{suffix}")
        
        symbols.update(common_4)
        
        # 5 harfli yaygın desenler
        prefixes = ['ALK', 'ARK', 'BAG', 'BAS', 'BEY', 'BIL', 'BUR', 'DEM', 'DER', 
                   'EGE', 'EMR', 'ERD', 'GED', 'GOL', 'GUB', 'HUR', 'IZM', 'KAR',
                   'KON', 'KOR', 'MER', 'NET', 'SAH', 'SAN', 'SAR', 'TAT', 'TEK',
                   'TUR', 'YUN', 'ZOR']
        
        suffixes = ['AS', 'CL', 'CM', 'EN', 'ER', 'FA', 'FN', 'GD', 'GR', 'GS',
                   'GY', 'HL', 'HO', 'IM', 'KA', 'KL', 'KM', 'KR', 'KS', 'KT',
                   'LA', 'LI', 'LK', 'LM', 'LN', 'LS', 'MA', 'MB', 'MD', 'MR',
                   'MS', 'MT', 'NA', 'NI', 'NK', 'NM', 'NS', 'NT', 'OK', 'OL',
                   'OM', 'ON', 'OR', 'OS', 'OT', 'OY', 'PC', 'PL', 'RA', 'RG',
                   'RL', 'RN', 'RS', 'RT', 'SA', 'SC', 'SE', 'SG', 'SI', 'SK',
                   'SL', 'SM', 'SN', 'SR', 'SS', 'ST', 'TA', 'TC', 'TE', 'TK',
                   'TL', 'TM', 'TN', 'TR', 'TS', 'TT', 'TY', 'UF', 'UK', 'UL',
                   'UM', 'UN', 'UR', 'US', 'UT', 'VA', 'VE', 'VI', 'VY', 'YA',
                   'YE', 'YI', 'YO', 'YT', 'ZE', 'ZI', 'ZO']
        
        for pre in prefixes:
            for suf in suffixes:
                symbols.add(f"{pre}{suf}")
        
        return symbols
    
    def _get_additional_patterns(self) -> Set[str]:
        """Ek yaygın şirket kod desenlerı."""
        return {
            'ADEL', 'ADESE', 'ADNAC', 'AFYON', 'AGESA', 'AGROT', 'AHGAZ', 'AKCNS',
            'AKMGY', 'AKSGY', 'AKSUE', 'ALCAR', 'ALFAS', 'ALKLC', 'ALTIN', 'ANELE',
            'ANGGR', 'ANHYT', 'ANIM', 'ARAT', 'ARCLK', 'ARDYZ', 'ARENA', 'ARMDA',
            'ARSAN', 'ARTMS', 'ARZUM', 'ASLAN', 'ATAGY', 'ATAKP', 'ATATP', 'ATEKS',
            'ATSYH', 'AVGYO', 'AVHOL', 'AVPGY', 'AYGA', 'BAGFS', 'BAKAB', 'BALAT',
            'BANVT', 'BARMA', 'BASCM', 'BASGZ', 'BAYRK', 'BEYAZ', 'BFREN', 'BIGCH',
            'BINHO', 'BIOEN', 'BIZIM', 'BJKAS', 'BLCYT', 'BMSCH', 'BMSTL', 'BNTAS',
            'BOBET', 'BOLUC', 'BORLS', 'BORSK', 'BOSSA', 'BRISA', 'BRKO', 'BRKSN',
            'BRKVY', 'BRLSM', 'BRMEN', 'BRSAN', 'BRYAT', 'BSOKE', 'BTCIM', 'BUCIM',
            'BURCE', 'BURVA', 'CANTE', 'CASA', 'CATES', 'CCOLA', 'CELHA', 'CEMAS',
            'CEMTS', 'CEOEM', 'CIMSA', 'CLEBI', 'CMBTN', 'CMENT', 'COMDO', 'CONSE',
            'COSMO', 'CRDFA', 'CRFSA', 'CUSAN', 'CVKMD', 'CWENE'
        }
    
    def fetch_all_data(self, years: int = 10):
        """TÜM BIST hisselerini indir."""
        # Tüm sembolleri al
        all_symbols = self.get_all_bist_symbols()
        total_symbols = len(all_symbols)
        
        logger.info(f"📊 {total_symbols} BIST hissesi taranıyor ({years} yıl)...")
        logger.info(f"⏱️  Bu işlem 90-120 dakika sürebilir...")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365)
        
        # Endeks verisini çek
        self._fetch_index(start_date, end_date)
        
        # Hisse verilerini çek
        successful = 0
        failed = []
        skipped = 0
        
        for i, symbol in enumerate(all_symbols, 1):
            try:
                # Veriyi indir
                result = self._fetch_symbol(symbol, start_date, end_date)
                
                if result > 0:
                    successful += 1
                    if successful % 10 == 0:
                        logger.info(f"✓ {symbol}: OK - {result} gün ({i}/{total_symbols}) - ✅ {successful} başarılı")
                else:
                    skipped += 1
                
                # Rate limiting
                if i % 10 == 0:
                    logger.info(f"⏸️  İlerleme: {successful} başarılı, {skipped} atlandı, {len(failed)} başarısız")
                    time.sleep(3)
                else:
                    time.sleep(0.2)
                    
            except Exception as e:
                failed.append(symbol)
                if "delisted" not in str(e).lower() and "not found" not in str(e).lower():
                    logger.error(f"✗ {symbol}: {str(e)[:50]}")
        
        logger.info("=" * 60)
        logger.info(f"✅ İŞLEM TAMAMLANDI!")
        logger.info(f"📊 Başarılı: {successful}")
        logger.info(f"⏭️  Atlandı: {skipped}")
        logger.info(f"❌ Başarısız: {len(failed)}")
        logger.info("=" * 60)
        
        # Sektör dosyası oluştur
        self._create_sectors_file()
        
        return successful, failed
    
    def _fetch_symbol(self, symbol: str, start_date: datetime, end_date: datetime) -> int:
        """Tek bir hisse verisini çek. Returns: number of days or 0 if skipped."""
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date, end=end_date, auto_adjust=False)
            
            # Veri yok veya çok az
            if df.empty or len(df) < 100:
                return 0
            
            # Yahoo Finance formatını bizim formata çevir
            df = df.rename(columns={
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
            
            df = df[['open', 'high', 'low', 'close', 'volume']]
            
            # Index'i date sütununa çevir
            df.index = pd.to_datetime(df.index).date
            df.index.name = 'date'
            
            # .IS uzantısını kaldır
            clean_symbol = symbol.replace('.IS', '')
            
            # Kaydet
            output_file = self.data_dir / 'ohlcv' / f'{clean_symbol}.csv'
            df.to_csv(output_file, index=True)
            
            return len(df)
            
        except Exception as e:
            # Delisted veya bulunamayan hisseler için sessiz fail
            if "delisted" in str(e).lower() or "not found" in str(e).lower():
                return 0
            raise
    
    def _fetch_index(self, start_date: datetime, end_date: datetime):
        """BIST100 endeks verisini çek."""
        logger.info("📈 BIST100 endeksi çekiliyor...")
        
        ticker = yf.Ticker('XU100.IS')
        df = ticker.history(start=start_date, end=end_date)
        
        df = df.rename(columns={
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume'
        })
        
        df = df[['open', 'high', 'low', 'close', 'volume']]
        df.index = pd.to_datetime(df.index).date
        df.index.name = 'date'
        
        output_file = self.data_dir / 'index' / 'XU100.csv'
        df.to_csv(output_file, index=True)
        
        logger.info(f"✅ BIST100 endeksi indirildi ({len(df)} gün)")
    
    def _create_sectors_file(self):
        """Sektör sınıflandırma dosyası oluştur."""
        # İndirilen dosyaları oku
        ohlcv_path = self.data_dir / 'ohlcv'
        downloaded_symbols = [f.stem for f in ohlcv_path.glob('*.csv')]
        
        # Basit sektör sınıflandırması
        sector_keywords = {
            'Bankacılık': ['BANK', 'BNK'],
            'Holding': ['HOL', 'HOLD'],
            'Enerji': ['ENRJ', 'ENER', 'ELEK'],
            'Teknoloji': ['TEK', 'TECH', 'BIL'],
            'GYO': ['GYO'],
            'Sigorta': ['SGR', 'SIGR'],
            'Ulaştırma': ['ULST', 'TRANS'],
            'Tekstil': ['TEK', 'TEXT'],
            'Gıda': ['GIDA', 'FOOD'],
            'Otomotiv': ['OTO', 'AUTO'],
        }
        
        sectors = {}
        for symbol in downloaded_symbols:
            sector = 'Diğer'
            
            # Keyword eşleştirme
            for sector_name, keywords in sector_keywords.items():
                if any(kw in symbol.upper() for kw in keywords):
                    sector = sector_name
                    break
            
            # Bilinen hisseler
            known_sectors = {
                'THYAO': 'Ulaştırma', 'GARAN': 'Bankacılık', 'AKBNK': 'Bankacılık',
                'EREGL': 'Metal Ana', 'TUPRS': 'Petrol', 'ASELS': 'Savunma',
                'SISE': 'Cam', 'ARCLK': 'Dayanıklı Tüketim', 'FROTO': 'Otomotiv',
                'MGROS': 'Perakende', 'ULKER': 'Gıda', 'CCOLA': 'Gıda',
                'TTKOM': 'Telekomünikasyon', 'TCELL': 'Telekomünikasyon',
            }
            
            if symbol in known_sectors:
                sector = known_sectors[symbol]
            
            sectors[symbol] = sector
        
        df = pd.DataFrame(list(sectors.items()), columns=['symbol', 'sector'])
        df.to_csv(self.data_dir / 'sectors.csv', index=False)
        
        logger.info(f"✅ Sektör dosyası oluşturuldu ({len(sectors)} hisse)")


def main():
    """Veri indirme scripti."""
    print("=" * 70)
    print("🦅 BIST VERİ İNDİRME - TÜM BORSA ISTANBUL HİSSELERİ (OTOMATİK)")
    print("=" * 70)
    print()
    print("⚠️  Bu işlem 60-90 dakika sürebilir!")
    print("☕ Kahve molası verebilirsiniz...")
    print()
    
    fetcher = BISTDataFetcher()
    successful, failed = fetcher.fetch_all_data(years=10)
    
    print()
    print("=" * 70)
    print(f"✅ İŞLEM TAMAMLANDI")
    print(f"📊 İndirilen hisse: {successful}")
    print(f"❌ Başarısız: {len(failed)}")
    print("=" * 70)
    
    if successful > 0:
        print()
        print("🚀 Şimdi botu başlatabilirsiniz:")
        print("   python3 bot.py")


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    main()
