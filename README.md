# LLM Data Masking (TR PII)

Türkçe odaklı hibrit PII maskeleme aracı. **TC Kimlik (checksum’lı), Telefon, E-posta, Plaka, Kurum (ORG), İsim, Tarih** gibi öğeleri yakalar ve `{LABEL_n}` formatında deterministik şekilde maskeler. PoC amaçlı geliştirilmiştir.

## Özellikler
- **NLP**: spaCy TR (`tr_core_news_trf`) + opsiyonel spaCy EN (`en_core_web_sm`)
- **Presidio**: E-posta, telefon + özel regex tanıyıcılar (PLATE/WAREHOUSE/MATERIAL)
- **Heuristik & Regex**: ORG sonekleri (A.Ş., Ltd., ŞTİ., Üniversitesİ, Belediyesi…), TitleCase/ALLCAPS isim, tarih kalıpları, 444’lü numaralar
- **Çakışma çözümü**: alan + kaynak önceliği
- **Deterministik mask**: `run_id` ile DB tabanlı ya da oturum içi

## Kurulum
```bash
git clone https://github.com/taylnAydin/llm_data_masking.git
cd llm_data_masking
pip install --upgrade pip
pip install -r requirements.txt

# (Gerekirse manuel model yükleme seçenekleri)
# Türkçe model (alternatif)
# pip install https://huggingface.co/turkish-nlp-suite/tr_core_news_trf/resolve/main/tr_core_news_trf-1.0-py3-none-any.whl
# İngilizce model (opsiyonel alternatif)
# python -m spacy download en_core_web_sm


## Notlar

- **TC Kimlik**  
  Regex + **checksum zorunlu**; hatalı diziler elenir.

- **Telefon**  
  TR format doğrulaması yapılır; yıl içeren diziler telefon sanılmaz.  
  **444’lü hatlar** özel-case olarak telefon kabul edilir.

- **Mask formatı**  
  `{LABEL_n}`  
  - Normalizasyon kuralları:  
    - `PHONE` / `TC_KIMLIK` → yalnız rakamlar  
    - `EMAIL` → `casefold()`  
    - `PLATE` / `WAREHOUSE` / `MATERIAL` → `upper()`  
    - Diğerleri → Unicode NFKC + whitespace sıkıştırma

- **Çakışma çözümü**  
  1. Önce **alan önceliği** (ör: `TC_KIMLIK` > `PHONE` > `EMAIL` > …)  
  2. Eşitse **kaynak önceliği** (Presidio > spaCy > Regex)  
  3. Yine eşitse ilk bulunan korunur

- **Performans**  
  - spaCy ve Presidio motorları **cache’lenir** (ilk yüklemeden sonra tekrar yüklenmez)  
  - Lowercase kişi sondajı **rate-limited** (maks. 60 probe)

- **Opsiyonel EN modeli**  
  - `en_core_web_sm` yüklü değilse pipeline içindeki EN kontrol adımı otomatik atlanır.



## Kullanım

Test dosyalarını çalıştırarak örnekleri görebilirsiniz:

```bash
# Örn: ORG maskeleme testleri
python -m tests.test_orgs

# Örn: PLATE maskeleme testleri
python -m tests.test_plates

--- [1] ---
Original: ASELSAN yeni bir sözleşme imzaladı.
  Tespit edilen ORG: 'ASELSAN'
    ↳ Metinde 1 kez geçti, tespit+maskelenen 1 kez.
  Toplam üretilen ORG token sayısı: 1
  'ASELSAN' -> {ORG_1}
Masked Text: {ORG_1} yeni bir sözleşme imzaladı.