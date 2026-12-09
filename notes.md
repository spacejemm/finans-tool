# Notlar

## Proje fikri (30 Kas 2026)

Claude Code ile kişisel bir finans takip aracı. Kullandığım üyelik platformundan bağımsız, sadece kendim için.

### Kapsam
- Evren: S&P 500 ve Nasdaq'ta işlem gören şirketler.
- İki liste:
  1. **Yatırım yaptıklarım** (portföy)
  2. **Takip ettiklerim** (watchlist) — yatırım yapmadıklarım, aynı özellikler geçerli.

### İstenen özellikler
1. **Kritik seviye takibi**: günlük ortalamalar (50-DMA, 200-DMA, 52 haftalık vb.) ve fiyatın bunlara yaklaşması; hepsini izleyebileceğim bir ekran.
2. **Bildirim**: fiyat kritik seviyeye yaklaşınca anlık bildirim.
3. **Günlük özet mesajı**: her gün otomatik gönderilsin.
4. **Portföy ekranı**: portföyümün durumunu gösteren pano (aşağıdaki referanslara benzer).
5. **Haber akışı**: yatırım yaptığım/takip ettiğim firmalarla ilgili haberler tek ekranda; Twitter/X dahil önemli gelişmeler anlık bildirim veya özet olarak, **kaynak linkiyle** birlikte gelsin. (Nasıl yapılacağı açık soru: haber API'leri, RSS, X erişimi, özetleme için LLM vb.)

### Referans ekranlar
- **Watchlist tablosu (AlphaSpace tarzı)**: Sembol, fiyat, günlük değişim, mini gün grafiği, pre/post-market, P/E, Forward P/E, PEG, 50-DMA ve 200-DMA değeri + fiyata uzaklık %, 52-DMA. Örnek semboller: RKLB, LLY, ASTS, VOO, QQQM. Sekmeler: Summary / Holdings / Fundamentals / özel görünüm.
- **Portföy panosu (örnek üyelik platformu)**: toplam portföy değeri, bugün/hafta/MTD/kayıttan beri K/Z (SPX, NDX, IXIC kıyaslı), alt portföy dağılımı (donut + tablo), toplam performans grafiği (1H/MTD/1A/3A/YTD/All, ATH'den uzaklık), "bugün senin için" özeti, yaklaşan bilanço uyarısı, bildirimler.
- **Pozisyon tablosu**: hisse, trend skoru, lot, ort. maliyet, bugünkü fiyat, pozisyon değeri, günlük K/Z ($ ve %), toplam K/Z, anlık K/Z; işlem ekleme, kapatma, detay butonları.

### Kararlar (30 Kas 2026)
Eklenecek özellikler (onaylandı):
- **Bilanço takvimi**: yaklaşan bilançolar için birkaç hafta önceden uyarı + küçük takvim ekranı (portföy ve takip listesindeki şirketler).
- **Özel alarm kuralları** (kullanıcı tanımlı).
- **Yoğunlaşma uyarısı** (tek hisse/sektör ağırlığı).
- **Endeks kıyaslaması** (SPX/NDX).
- **Insider ve SEC takibi** (Form 4, 8-K vb.).
- **LLM ile haber özeti** (kaynak linkli).
- Bildirim kanalı: **Telegram veya WhatsApp** (WhatsApp için resmi API/iş hesabı gerekir, Telegram bot çok daha kolay).
- Veri kaynağı: **Twitter/X'ten vazgeçildi** (ücretli API). Finnhub/FMP, Yahoo Finance haberleri, SEC EDGAR + LLM özeti.
- Strateji: uzun vadeli büyüme (ana), küçük pay dip alım ve trend takibi, çok küçük pay opsiyon (detay `const.md`).
- Portföy bilgisi `const.md`'den çıkarıldı, `private/portfolio.md`'de (gitignore). Repo önce private, sonra public olabilir.
- **Strateji tarayıcı**: bir yatırım stratejisi tanımlanıp mevcut setup'lar taranacak (spec'ler tartışılacak). Strateji belirlenince `const.md`'ye yazılır.
- GitHub reposu açılacak; Railway örnek platformuna bakılacak (giriş Edge'de kullanıcıda).
- `const.md` oluşturuldu: kalıcı gerçekler (portföy, strateji); `CLAUDE.md`/`AGENT.md` ona referans veriyor.

### Olası ek fikirler
- Yaklaşan **bilanço takvimi** ve bilanço öncesi uyarı.
- Kullanıcı tanımlı **alarm kuralları** (örn. 200-DMA'ya %2 kala, RSI eşiği, hacim patlaması).
- Pozisyon başına **işlem günlüğü / alım nedeni notu**.
- Portföy dağılımı (sektör/tema) ve **konsantrasyon uyarısı**.
- Endeksle (SPX/NDX) **kıyaslama**.
- Insider alım-satım, analist hedef fiyatı değişimi, SEC bildirimleri (8-K) takibi.
- Haber tekrarlarını birleştirip önem sırasına koyan **LLM özeti**.

### Açık sorular
- Bildirim kanalı: Telegram, e-posta, push, Discord?
- Veri kaynağı: ücretsiz mi (yfinance vb.) ücretli API mi (FMP, Polygon, Finnhub)?
- Twitter/X erişimi: resmi API ücretli; alternatifler gerekebilir.
- Çalışma ortamı: yerel mi, sunucuda (örn. Railway) mı? Bildirimler için sürekli çalışan bir servis gerekir.
- Örnek platformun ayrıntılı incelemesi ve adresi: `private/notes-private.md` (repoya girmez).

## Sıradaki işler (8 Ara 2026'da bırakıldı; sonraki oturumda buradan devam)

### 5 Ara 2026: GitHub zamanlanmış işleri güvenilmez (karar bekliyor, ÖNCELİKLİ)
- Kullanıcı Cumartesi sabahı mesaj geldiğini sordu. Sebep: Cuma gecesinin "Kapanış sonrası" turları (`after-close.yml`) GitHub
  gecikmesiyle 07:28 ve 10:56 TSİ'de çalıştı; iki ayrı DMA mesajı gitti (ilk turda 82, ikincide 32 sembol verisi çekilemedi).
  Hafta sonu çalışan başka iş yok; `2-6` cron'u Cuma gecesinin UTC'de Cumartesi'ye düşen devamı.
- 4 Ara öğlen push'tan 5 Ara sabahına kadar zamanlanmış turlar: DMA 32 beklenen / 1 çalışan (o da seans sonrası),
  Bilanço sonuçları 2 / 1 (5,5 saat geç, pencere geçtiği için boş çıktı), Telegram butonları ~55 / 2, Kapanış sonrası 4 / 2 (3-5 saat geç).
- Çözüm önerisi (kullanıcı henüz seçmedi): işleri dış zamanlayıcı `workflow_dispatch` ile GitHub API'den tetiklesin
  (fine-grained PAT, sadece bu repo, Actions: write). Seçenekler: **cron-job.org** (önerilen; kodsuz, ekran ekran tarif edilecek)
  veya **Cloudflare Workers** (dakikada bir cron, takvim repoda kod olarak). Hangisi seçilirse workflow'lardaki `schedule` kaldırılacak
  (çift çalışma/çift mesaj olmasın).
- Ek öneri: Kapanış sonrası her tur ayrı mesaj atmasın, tüm semboller tamamlanınca tek özet mesaj (kullanıcıya önerildi, cevap bekliyor).
- Kullanıcıya açıklandı: "4 tur" = Tiingo 50 istek/saat sınırı yüzünden ~130 sembolün kapanış fiyatı gece 4 saate bölünerek çekiliyor.
- Kullanıcı projeye telefondan da devam etmek istiyor (bulut oturumunda `.env`/`private/` yok; gerekirse secret'lar ortam değişkeni olarak).

### 7 Ara 2026: cron-job.org seçildi, tek mesaj yapıldı
- 7 Ara kontrolü: Sabah işleri ve Haftalık öneri ~12 saat geç çalıştı, DMA hiç çalışmadı, butonlar 6-9 saatte bir.
- **Karar: cron-job.org** (kullanıcı onayladı). Sıra: kullanıcı fine-grained PAT (sadece finans-tool, Actions: write) +
  cron-job.org hesabı açar → işler kurulur → çalıştığı görülünce workflow'lardaki `schedule` satırları kaldırılır.
- Kapanış sonrası tek mesaj yapıldı (58c78b9): `check_alerts --hold-if-incomplete`; workflow girdileri
  `final` (ara turlarda "false") ve `fundamentals` (sadece 1. turda "true").
- cron-job.org 9 iş kuruldu (`scripts/setup_cronjobs.py`), workflow `schedule`'ları kaldırıldı, push edildi; 23:30 TSİ ilk tetik başarılı.
- Panel: Özet (5 sütun) / Geniş (pozisyon+teknik) / Temel (değerleme, büyüme, marj, borç, beta, yıl başı) görünümleri (add64e3).
  Neon `fundamentals` tablosuna 7 sütun eklendi (init_db eksik sütunları ekliyor). Render web servisi kuruldu, adres kontrol edilecek.
- 23/5 işlem 6 Ara'da başladı. Karar önerisi: DMA normal seans kapanışıyla kalsın; sabah mesajına gece seansı hareketleri
  (±%3, bilanço tepkisi). Önce ücretsiz Finnhub'ın gece fiyatı verip vermediğini test et (8 Ara sabahı).
- Dağınıklık konuşuldu: servis sayısı değil, sessiz arıza risk. Öneri: işler çalışmazsa Telegram'a haber veren bekçi kontrolü.

### 9 Ara 2026: seans içi DMA gürültüsü
- Kullanıcı "saatten bağımsız, tek hisselik bildirimler" sordu. Arıza yoktu: seans içi anlık DMA uyarılarıydı. Ama o gün 7 kesişmenin
  5'i (COHR, MGV, RKLB, VYM, MRK) gün içinde geri dönmüştü → gürültü.
- **Karar (kullanıcı seçti):** seansta sadece ortalamayı en az %1 farkla kesenler anında gider (`LIVE_CROSS_MIN_PCT`); "kritik" yakınlık ve
  kıl payı kesişmeler durum değiştirmeden kapanış sonrası tek mesaja kalır (cda731c).
- Kontrol: 10 Ara seansında anlık mesaj sayısı azaldı mı, kapanış mesajında bekletilenler geldi mi?
- Kullanıcı sırayı onayladı: (1) uyarı kaydı → (3) Render uyanık tutma ping'i → (2) bekçi kontrolü → (4) önem derecesine göre sessiz
  Telegram bildirimi; sonra mevcut liste (sektör sözlüğü, Cuma sektör raporu, günlük özet).
- (1) YAPILDI: `sent_alerts` tablosu + `app/alert_log.py`; DMA, bilanço takvimi ve bilanço sonucu (ilk mesaj) gönderilince yazılır;
  panelde "Son uyarılar · 7 gün". Panel açıklamaları yeni DMA kuralına göre düzeltildi.
- (3) YAPILDI: cron-job.org "finans · Panel uyanık tut", 10 dk'da bir GET /health, 04-22 UTC (07:00-01:59 TSİ), ~590 saat/ay
  (Render ücretsiz 750 saat).
- (2) YAPILDI: bekçi. (a) Her workflow'un sonunda `failure() || cancelled()` ise curl ile Telegram'a "X işi hata verdi" + run linki
  (bağımlılıksız). (b) `app/jobs/watchdog.py`, sabah işinin sonunda (always): kapanış fiyatı eksik hisse, son seansta canlı fiyat,
  36 saatte haber, 30 saatte bilanço takvimi; sorun yoksa susar. Tatil ertesi yanlış alarm verebilir. 15 dk'lık işler (DMA, butonlar)
  kalıcı bozulursa her turda mesaj atar (bilerek: gerçek arıza). Hata adımı gerçek bir hatayla henüz denenmedi.
- (4) YAPILDI: `send_message(..., loud=)`, varsayılan sessiz; 00-08 TSİ her şey sessiz. Sesli: seans içi portföy kesişmesi,
  portföy bilanço sonucu, portföyde yarın bilanço / tarih değişikliği, bekçi, hata adımı.
- Haberler (a, b, c) YAPILDI: `app/news_digest.py` (seçim kuralları: kişiler/konular/makro desenleri, tıklama tuzağı, tekrar birleştirme),
  `app/jobs/morning_news.py` (sabah 09:00 TSİ, sessiz; Pazartesi 72 saat; sınırlar: portföy 2/hisse 15 toplam, takip 1/10,
  gündem 2/kişi 15, makro 12; 3800 karakterde bölünür). `app/jobs/update_macro_news.py` + `macro-news.yml`: Finnhub genel + Fed RSS,
  sembol `@MACRO`/`@FED`, 4 saatte bir (cron-job.org) ve sabah işinde. Ayar gerekirse: kullanıcı geri bildirimiyle desenler.
- **Sektör adı kararı (kullanıcı):** İngilizce kalabilir, Türkçe sözlüğe gerek yok; yeter ki Yahoo `industry` şirketin gerçek işini
  doğru göstersin → haftalık öneride birkaç örnekle doğruluk kontrolü (14 Ara mesajında bak).
- NYSE tatilleri YAPILDI: `app/market.py` kurallarla hesaplar (Paskalya, gözlem kuralları); is_regular_session, expected_last_session,
  bekçi ve panel tatili bilir. Yarım günler ele alınmaz. (Paket kurulumu izin almadı; `holidays` kullanılmadı.)
- Gün sonu portföy özeti YAPILDI: `app/daily_summary.py`; kapanış sonrası turda (`--daily-summary`) veri tamamsa günde bir kez,
  DMA uyarılarıyla aynı mesajda: toplam değer, günlük $/%, S&P 500 (SPY) / Nasdaq 100 (QQQ) kıyası, en çok yükselen/düşen 3.
  Tekrar engeli: sent_alerts source=summary. Kontrol: 10 Ara gecesi ilk özet geldi mi.
- Haberler: toplanıyor ama hiçbir yerde gösterilmiyor (günlük özet yapılmadı). 90 günden eskiler silinir (08d0b44), uyarı kaydı 180 gün.
  Kullanıcı sordu "neden kaydediyoruz, haber bildirimi yok". Sıra: bekçi → **haberler**:
  (a) sabah mesajına portföy/takip listesinin son 24 saatteki "önemli" haberleri (başlık + link, en fazla 10);
  (b) **gündem haberleri** (kullanıcı istedi): şirket dışı, sektörü etkileyen kişi/konu haberleri (Amodei/Anthropic, Jensen Huang, Musk,
  Altman/OpenAI, Lisa Su, ihracat kısıtları...). Finnhub genel akışı zayıf (100 haber/~1,5 gün, Amodei/Huang yok) ama bizim şirket
  haberlerimizde bol var (2 haftada Huang 614, Musk 648, Amodei 22); çoğu filtrede "unrelated" işaretli → **ilgisizleri silme fikri iptal**.
  Yapılacak: kişi/konu listesiyle eşleştir (başlıkta geçen), aynı başlığı birleştir, tıklama tuzağı ("Should You Buy" vb.) ele,
  kişi başına günde 1-2. Liste ve makro kararı `const.md`'de (Trump, Warsh, Powell + Fed/makro; 10 sınırı yok).
  (c) **makro haberler**: Finnhub genel akış (Reuters/CNBC) birkaç saatte bir saklanır + Fed RSS (press_all.xml, speeches.xml çalışıyor).
- **Gece seansı maddesi düştü** (kullanıcı: 23/5 artık normal, konuşulmuştu); DMA normal seans kapanışıyla devam.

### Önce kontrol et (yeni oturumun ilk işi)
9 Ara'da çok şey yayına girdi; ilk gerçek çalışmalarını kontrol et (`gh run list -L 40`, panelde "Son uyarılar"):
- **Seans içi DMA (10 Ara):** anlık mesaj sayısı azaldı mı (sadece %1+ kesişmeler)? Kıl payı/kritikler kapanış mesajında mı geldi?
- **Gün sonu özeti (9→10 Ara gecesi, 02:20-05:20 TSİ):** geldi mi, sessiz miydi, rakamlar panelle tutuyor mu, tek sefer mi?
- **Sabah haberleri (10 Ara 09:00 TSİ):** mesaj geldi mi, bölündü mü, link/HTML hatası var mı; kullanıcının haber geri bildirimi.
- **Makro haberler:** `macro-news.yml` 4 saatte bir çalışıyor mu (`@MACRO`/`@FED` satırları artıyor mu)?
- **Bekçi:** sabah işinin sonunda sessiz mi (sorun yoksa mesaj yok)? Hata adımı gerçek bir hatada henüz görülmedi.
- **Haftalık sektör raporu (12 Ara Cmt 10:00 TSİ):** ilk gönderim; portföy haftalık satırı ve makro bölümü dolu mu?
- **Bilanço sonucu mesajları:** AVGO (9 Ara amc), CIEN (10 Ara bmo), PL (10 Ara amc): geldi mi, rakamlarla düzenlendi mi, sesli miydi?
- **14 Ara Pazartesi:** haftalık öneri ilk cron-job.org gönderimi + Yahoo sektörlerinin doğruluğu.
- Bilgi: cron-job.org turları 9 Ara'da düzenli çalışıyordu (DMA 15 dk, butonlar 15 dk). Fiyat geçmişi: DRAM, EUV, NASA, SKHY, SPCX
  200 günden kısa (yeni halka arz; SMA200 yok, normal).

### Yapılacaklar (sırayla)
1. ~~Cuma haftalık sektör raporu~~ YAPILDI (9 Ara): `app/weekly_report.py`, `app/jobs/weekly_sectors.py`, `weekly-sectors.yml`;
   Cumartesi 07:00 ve 09:00 UTC (ikincisi Tiingo limiti yedeği; hafta başına bir kez, sent_alerts source=weekly).
   İçerik: 11 SPDR ETF haftalık % (emoji ısı haritası, <pre> tablo), S&P/Nasdaq, portföy haftalık % + en çok yükselen/düşen,
   haftanın makrosu (8) ve öne çıkanları (10): haberler benzerlikle kümelenir, kaç farklı yayın kuruluşunda çıktığına göre sıralanır.
   İlk gerçek gönderim 12 Ara Cumartesi: kontrol et. (Test sırasında Tiingo saatlik limiti doldu: önizlemeyi sık çalıştırma.)
2. **Sektör doğruluğu**: haftalık öneride Yahoo `industry` şirketin gerçek işiyle uyuşuyor mu (İngilizce kalır, sözlük iptal).
3. Fikirler: DMA uyarısında "1 hafta sustur" butonu (buton altyapısı hazır); Telegram'dan takipten çıkarma (şimdilik panel);
   tedarikçi/müşteri ilişkisi için LLM.
- Bitenler: panel internette (Render, https://finans-tool.onrender.com, 7 Ara); günlük özet = sabah haberleri + gün sonu özeti (9 Ara).
- Düştü: "60 gün commit olmazsa işler durur" (sadece GitHub `schedule` için geçerli; işler cron-job.org'dan dispatch ile başlıyor).

### 4 Ara 2026'da yapılanlar (özet)
- Temiz geçmiş force push edildi; repo **public** (Actions logları maskeli: `app/jobs/__init__.py`, sembol/mesaj/hata ayrıntısı yazılmaz).
- Veri **Neon Postgres**'te (Frankfurt), yerel `.env` de Neon'u gösteriyor; `finans.db` yerelde yedek. Panel toplu sorgularla ~1 sn.
- Secret'lar: DATABASE_URL, TIINGO_API_KEY, FINNHUB_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, SEC_USER_AGENT
  (SEC iletişim bilgisi sadece `.env` ve secret'ta; repoya yazma).
- Workflow'lar: `dma.yml` (hafta içi 13-20 UTC 15 dk), `after-close.yml` (23:20, 00/01/02:20 UTC), `morning.yml` (06:00 UTC),
  `results.yml` (bilanço sonucu; 09:30/10:30 ve 19:00/20:00 UTC tetik, pencere ABD saatiyle), `weekly-peers.yml` (Pzt 05:30 UTC),
  `telegram-buttons.yml` (15 dk'da bir).
- Telegram mesajlarında takip listesi 👁 yerine ayrı "Portföy / Takip listesi" başlıkları. Telegram gönderimi 3 deneme yapar.
- Bilanço sonucu: SEC 8-K Item 2.02 (dakikada bir) ya da rakamın görünmesi tetikler; mesaj rakamlar gelince düzenlenir.
  EPS: Finnhub/Yahoo (önce gelen), gelir: Finnhub. CRWD aslında 23 Kas bmo açıklamış (eski not yanlıştı).
- Haftalık bağlantılı bilançolar: Finnhub peers (gürültülü: THO→TSLA gibi; karşılıklılık filtresi işe yaramadı) + $2B piyasa değeri eşiği,
  en fazla 15 öneri, tek "takibe ekle" butonu (basılmayana işlem yok). Tanıtım: sektör + kısa açıklama (Yahoo), şirket başına en fazla 5 kez.
