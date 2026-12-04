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

## Sıradaki işler (4 Ara 2026'da devam)
1. **Neon Postgres + GitHub Actions** (4 Ara 2026'da kuruldu): veri Neon'da (Frankfurt), yerel `.env` de Neon'u gösteriyor;
   `finans.db` yerelde yedek olarak duruyor. Secret'lar eklendi (DATABASE_URL, TIINGO, FINNHUB, TELEGRAM x2).
   Workflow'lar: `dma.yml` (hafta içi 13-20 UTC 15 dk'da bir), `after-close.yml` (23:20 + 00/01/02:20 UTC; temel metrik ilk turda),
   `morning.yml` (06:00 UTC = 09:00 TSİ; bilanço uyarısı + haberler). İlk elle çalıştırma başarılı.
   Repo 4 Ara'da **public** yapıldı. Actions logları maskeli (app/jobs/__init__.py: sembol, mesaj içeriği, hata ayrıntısı yazılmaz).
   Public repoda 60 gün commit olmazsa GitHub zamanlanmış işleri durdurur: gerekirse canlı tutma işi eklenecek.
   43 sembolün hiç fiyat geçmişi yoktu; Tiingo limitiyle Actions gece turlarında dolduracak, sonra kontrol et.
   Yerel bilgisayardaki zamanlanmış görev varsa (Görev Zamanlayıcı) kapatılmalı, Actions ile çift mesaj gitmesin.
2. **Bilanço sonucu mesajı** (4 Ara'da yapıldı, `results.yml` + `app/jobs/watch_results.py`): SEC 8-K Item 2.02 dakikada bir;
   açıklanınca mesaj (saat TSİ + basın bülteni linki), rakamlar gelince aynı mesaj düzenlenir. EPS: Finnhub ya da Yahoo (önce gelen),
   gelir: Finnhub. SEC tek tetik değil: CRWD gibi bildirimi bulunamayan olursa rakamın görünmesi de tetikler.
   **Kontrol et:** ilk gerçek bilançolar AVAV (8 Ara amc), AVGO (9 Ara amc), CIEN (10 Ara bmo), PL (10 Ara amc).
   `earnings_results` tablosunda announced_at / eps_at / rev_at farkı = Finnhub/Yahoo gecikmesi; yetersizse Claude API ile bültenden okuma.
   Not: CRWD 1 Ara değil 23 Kas bmo açıklamış (eski not yanlıştı). Kullanıcı Claude API yerine Finnhub+Yahoo seçti.
3. **Haftalık bağlantılı şirket taraması** (4 Ara'da yapıldı): `weekly-peers.yml` Pazartesi 08:30 TSİ, butonlar `telegram-buttons.yml`
   ile 15 dk'da bir işlenir. Kullanıcı otomatik ekleme yerine butonla onay istedi. Finnhub peers geniş (THO→TSLA, BRZE→WULF gibi
   gürültü); karşılıklılık filtresi işe yaramadı (ilişki hep simetrik), $2B piyasa değeri eşiği + mesajda piyasa değeri kondu.
   Tek "takibe ekle" butonu (Geç kaldırıldı). Şirket tanıtımı Yahoo'dan İngilizce; Türkçe istenirse Claude API ile çevrilebilir.
   Fikir: aynı buton altyapısıyla DMA uyarısında "1 hafta sustur". Tedarikçi/müşteri ilişkisi için ileride LLM.
4. **Cuma haftalık sektör raporu**: 11 SPDR sektör ETF'inin (XLK, XLF, XLV, XLE, XLY, XLP, XLI, XLB, XLU, XLRE, XLC) haftalık %
   değişimi ısı haritası olarak (Telegram), + haftanın sektör haberleri. Haber seçimi/özeti için LLM (Claude API anahtarı) önerildi,
   kullanıcı henüz karar vermedi; aynı anahtarla bilanço rakamları basın bülteninden anında okunabilir.
5. Günlük özet mesajı (09:00 TSİ + ABD kapanış sonrası) — MVP 4. adım.
6. **Paneli internete açmak** (kullanıcı 4 Ara'da onayladı, sıradaki iş): telefondan düzenleme için; Render gibi ücretsiz barındırma, DB zaten Neon.
   Panel notu: yerelde `uvicorn app.web:app --port 8001 --reload` ile açılıyor; 8000 portunda 30 Kas 22:41'den kalma eski bir sunucu (PID 26116) olabilir, eski kodla hata verir (kullanıcı kapatacak).
7. Tiingo saatlik limiti (50/saat): ~112 sembolde ilk geçmiş çekimi birkaç saate yayılıyor; Actions'ta portföy öncelikli sırayla sorun değil.
