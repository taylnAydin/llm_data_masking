"""
masking/utils/validators.py
---------------------------

Geçerlilik kontrol fonksiyonları:
- TC Kimlik numarası checksum
- TR telefon numarası doğrulama + "telefon gibi görünen ama değil" filtresi

Bu modül, regex ayrıntılarından bağımsız kalacak şekilde tasarlandı.
Telefon doğrulama için yalnızca rakam bazlı normalize ile çalışır.
"""

import re

# Yıl yakalama (telefon sanılan yıl/dizi karışımlarını elemek için)
_YEAR_RX = re.compile(r"\b(19\d{2}|20\d{2})\b")

# 444'lü özel numaralar (bunları telefon sayacağız)
_PHONE_FIX_RX = re.compile(r"\b444(?:[\s\-]?\d){3,4}\b")

def only_digits(s: str) -> str:
    """Metindeki tüm rakamları tut, diğer karakterleri at."""
    return re.sub(r"\D", "", s or "")

def is_valid_tc(s: str) -> bool:
    """
    TC Kimlik checksum doğrulaması.
    - 11 haneli olmalı
    - İlk hanesi 0 olamaz
    - 10. ve 11. hane checksum kuralına uygun olmalı
    """
    if not (len(s) == 11 and s.isdigit() and s[0] != "0"):
        return False
    d = [int(c) for c in s]
    d10 = ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10
    d11 = sum(d[:10]) % 10
    return d[9] == d10 and d[10] == d11

def looks_like_phone_start(s: str) -> bool:
    """Telefon başlangıcı gibi mi? (0, +, '(' ile başlama)"""
    return (s or "").lstrip().startswith(("0", "+", "("))

def is_valid_tr_phone(raw: str) -> bool:
    """
    TR telefon doğrulama (sadeleştirilmiş):
    - +90 / 90 / 0 ön ekleri normalize edilir
    - Sonunda 10 hane olmalı (baştaki '0' çıkarıldıktan sonra)
    - İlk hane 2/3/4/5 (sabit ve GSM başlangıçları)
    """
    s = only_digits(raw)
    if s.startswith("0090"):
        s = s[4:]
    elif s.startswith("90"):
        s = s[2:]
    if len(s) == 11 and s.startswith("0"):
        s = s[1:]
    if len(s) != 10 or not s.isdigit():
        return False
    return s[0] in "2345"

def is_false_phone(val: str) -> bool:
    """
    Telefon gibi görünen değerleri eleyip elememeye karar verir.
    - 444XXXX istisnasını telefon olarak KABUL eder
    - Telefon başlangıcı ve valid ise: False (yani false-phone değil)
    - Yıl örüntüsü var ve telefon başlangıcı yoksa: True (yanlış alarm)
    - Geri kalan durumlarda valid değilse: True
    """
    if _PHONE_FIX_RX.search(val or ""):
        return False
    if looks_like_phone_start(val) and is_valid_tr_phone(val):
        return False
    if _YEAR_RX.search(val or "") and not looks_like_phone_start(val):
        return True
    return not is_valid_tr_phone(val)