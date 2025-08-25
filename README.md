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
```bash

