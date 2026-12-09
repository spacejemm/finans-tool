# const.md — Projenin kalıcı gerçekleri

> Bu dosya projede değişmeyen/az değişen bilgileri tutar. Repo public olabileceği için **portföy, lot, maliyet, API anahtarı gibi kişisel/gizli bilgiler burada olmaz**; onlar `private/` klasöründe (gitignore'da). `CLAUDE.md` ve `AGENT.md` bu dosyaya referans verir. Geçici fikirler ve açık sorular için `notes.md`.

## Kullanıcı tercihleri
- Dil: Türkçe.
- Bildirim kanalı: Telegram veya WhatsApp (nihai seçim açık, bkz. `notes.md`).
- Evren: S&P 500 ve Nasdaq hisseleri.
- Twitter/X kullanılmayacak (ücretli API nedeniyle vazgeçildi). Haber kaynakları: Finnhub/FMP, Yahoo Finance, SEC EDGAR gibi.
- Portföy ve takip listesi: veritabanında (web panelinden düzenlenir); ilk yükleme kaynağı `private/portfolio.md`.

## Ürün kararları
- Arayüzler: **web paneli + Telegram botu** (ikisi de yapılacak).
- Bildirimler bilgisayar kapalıyken de çalışmalı → uygulama sürekli çalışan bir sunucuda (Railway) barınacak.
- **Telegram botu komut almaz**: kullanıcı Telegram'dan yazı/komut yazmaz. Tek istisna mesajlardaki **onay butonları** (4 Ara 2026 kararı; ör. haftalık öneride "takibe ekle / geç"); tıklamalar 15 dakikada bir işlenir, sadece kendi sohbetimizden gelen ve tanınan butonlar kabul edilir. Geri kalan tüm düzenleme (hisse ekleme/çıkarma, alarm kuralları) **web panelinden** yapılır. Bot, portföy ve takip listesini veritabanından okuyup ona göre aksiyon alır (alarm, özet).
- Telegram botu: ad `finanstool`, kullanıcı adı `finanstoolbot`. Token `.env`'de (`TELEGRAM_BOT_TOKEN`), asla repoda değil.
- **Her bildirim kaynağıyla gelir**: haber/SEC için orijinal link, fiyat/DMA için veri sağlayıcı adı ve veri zamanı.
- Günlük özet iki kez: **09:00 TSİ** (sabah) ve **ABD resmi seans kapanışından sonra**. Saatler TSİ, ABD saat değişimi (EST/EDT) takvimden hesaplanır.
- Portföy ve takip listesi **veritabanında** tutulur ve **web panelinden** (Düzenle sayfası) düzenlenir; `private/portfolio.md` yalnızca ilk yükleme kaynağıdır. Takip listesi = portföy dışındaki izlenen semboller (AI, yarı iletken, hyperscaler, portföydekilerin rakip/tedarikçileri); DMA ve bilanço uyarıları ona da uygulanır; mesajlarda "Portföy" ve "Takip listesi" ayrı başlıklar altında gruplanır (panelde 👁 ile işaretli).
- MVP'de işlem kaydı yok: sadece her hisse için **adet ve ortalama maliyet** elle tutulur. Maliyet doğruluğu için referans üyelik platformu esas alınır (ayrıntı `private/`).
- DMA alarmı iki kademe: %5 "yaklaşıyor" (günlük özete), %2 "kritik" (anında) + ortalamanın kesilmesi (anında). Hisse başına değiştirilebilir. Seviyeler resmi seans kapanışlarından hesaplanır.
- Haber bildirimi: haberler **günlük özete** girer; **anında** bildirim yalnızca çok net olaylar için (SEC bildirimleri, bilanço). Sıralama ve "neden önemli" cümlesi ileride LLM ile. Haber filtresi hiçbir haberi silmez, durum + gerekçe yazar; son 6 saatteki şirket haberi gürültü sayılmaz.
- **Yatırımcı bakışı, büyük çerçeve** (kullanıcı, 9 Ara 2026): "spekülatör değiliz, olayımız yatırım". Hisse haberlerinin yanında
  hisseden bağımsız **makro** (Fed, faiz, enflasyon, istihdam, ticaret/gümrük, genel ekonomi) ve **gündem** haberleri de gelir.
  Kişiler: Donald Trump, Kevin Warsh, Jerome Powell, Dario Amodei, Jensen Huang, Elon Musk, Sam Altman, Lisa Su, Mark Zuckerberg,
  Satya Nadella, Sundar Pichai. Konular: Fed/FOMC, enflasyon, istihdam, tahvil faizleri, gümrük/ticaret, çip ihracat kısıtları,
  yapay zekâ düzenlemeleri, veri merkezi yatırımları. Siyasi isimler (Trump, Musk) ekonomik bir kelimeyle birlikte geçmeli (gürültü).
  Günlük haber sayısı için sabit 10 sınırı yok (kullanıcı: "genişletebiliriz"); okunurluk için bölümlere ayrılır, Telegram 4096
  karakter sınırında mesaj bölünür. Kaynaklar: Finnhub şirket haberleri + Finnhub genel akış (Reuters/CNBC, son 100 haber; birkaç
  saatte bir çekilip saklanır) + Fed RSS (duyurular, konuşmalar).
- DMA anında bildirim: %2 kritik yaklaşma ve ortalamanın kesilmesi. Aynı uyarı tekrar gönderilmez; fiyat ortalamadan %7 uzaklaşınca uyarı yeniden kurulur. Bir çalıştırmadaki tüm uyarılar tek mesajda toplanır.
- Hosting: önce **neredeyse bedava** yol: alarm kontrolleri zamanlanmış betik (örn. GitHub Actions), web paneli ücretsiz katmanda, ücretsiz Postgres. Kod "alarm kontrol betiği" ve "web paneli" diye ayrı tutulur ki sonra tek sunucuya ($2-5/ay) taşınabilsin. Limitler kurulum sırasında doğrulanır.
- Hosting kararı (30 Kas 2026): şimdilik **GitHub Actions + public repo** (dakika sınırı yok) + ücretsiz bulut Postgres; ileride küçük bir sunucu ($5/ay) açılabilir. Portföy verisi repoda değil veritabanında durur.
- Veri kaynakları (onaylandı): fiyat geçmişi **Tiingo**, haber ve bilanço takvimi **Finnhub**, SEC bildirimleri **SEC EDGAR**; yedek yfinance. Kaynak, sağlayıcı katmanı arkasında tutulur (değiştirilebilir).
- Bilanço takvimi (Finnhub): **14, 7, 5, 3 ve 1 gün** kala Telegram uyarısı, her kademe bilanço başına bir kez; ilk görüldüğünde birden fazla kademe vadesi geldiyse sadece en yakını gider. Uyarısı gönderilmiş bilançonun tarihi kayarsa ayrıca bildirilir. Panelde 30 günlük takvim + tabloda "Bilanço" sütunu. Mesajda tipik açıklama aralığı TSİ olarak yazılır (Finnhub kesin saat vermez). İş günde bir kez (`python -m app.jobs.check_earnings`).
- **Bilanço sonucu** açıklanınca da mesaj istenir: açıklanma saati (TSİ) + EPS/gelir gerçekleşen vs beklenen + kaynak linki (yapılacak).
- **Haftalık bağlantılı bilançolar** (Pazartesi 08:30 TSİ): o hafta bilanço açıklayan, takip edilmeyen ama portföy/takip listesindeki hisselerin rakibi olan şirketler (Finnhub peers, piyasa değeri ≥ $2B, en fazla 15) tek "takibe ekle" butonuyla önerilir (basılmayana işlem yok; otomatik ekleme yok). Her öneride şirket adı, sektör ve kısa tanıtım (Yahoo, İngilizce) — aynı şirket için en fazla 5 kez.
- **Haftalık sektör raporu** (Cuma kapanışından sonra): sektörlerin haftalık % değişimi (ısı haritası) + o haftanın sektörlerle ilgili önemli haberleri (yapılacak).
- Panelde temel metrikler (Finnhub, günde bir): P/E (TTM), Forward P/E, PEG (TTM), son çeyrek gelir büyümesi (YoY), 52 hafta zirvesinden uzaklık, piyasa değeri. Tabloda "Özet / Temel" görünüm geçişi.
- MVP sırası: (1) watchlist/portföy tablosu + DMA uzaklığı, (2) DMA yakınlık alarmı (Telegram), (3) bilanço takvimi + uyarı, (4) günlük özet mesajı. Sonra: haber özeti, SEC/insider, özel alarm kuralları, yoğunlaşma, endeks kıyası, strateji tarayıcı.

## Yatırım stratejisi
- **Ana strateji (çekirdek): uzun vadeli büyüme.**
- **Küçük pay: dip alım.**
- **Küçük pay: trend takibi.**
- **Çok küçük pay: opsiyonlar.**
- Pay yüzdeleri henüz belirlenmedi; belirlenince buraya yazılacak.
- Giriş/çıkış kriterleri ve risk kuralları henüz belirlenmedi.
