import re

# --- EMAIL ---
EMAIL_PATTERN = re.compile(
    r"(?i)\b"                                        # case-insensitive + kelime sınırı
    r"[A-Z0-9._%+\-\u00C0-\u024F\u1E00-\u1EFF]+"     # local-part (IDN harfleri dahil)
    r"@"                                             # at
    r"(?:[A-Z0-9\u00C0-\u024F\u1E00-\u1EFF-]+\.)+"   # label.
    r"[A-Z\u00C0-\u024F\u1E00-\u1EFF]{1,63}"         # TLD
    r"\b"
)

# --- PHONE (TR ağırlıklı yaygın formatlar + opsiyonel uzantı/ext) ---
PHONE_PATTERN = re.compile(
    r"""
    \b
    (?: (?:\+90|0)\s* )?                           # opsiyonel TR öneki
    (?:
        \(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{4}       # 5xx 111 2233 | (212) 123 4567
      | \d{3}[\s\-]?\d{3}[\s\-]?\d{4}             # 850 222 0222
      | 444\s?\d{3,4}                             # 444XXXX / 444 XXXX
      | 444\s?\d\s?\d{3}                          # 444 0 444 / 444 1 444
      | \d{2,4}[\s\-]?\d{2,4}[\s\-]?\d{2,4}       # genel/uluslararası fallback
    )
    (?=
        (?:\s*(?:ext|x|dahili)\.?\s*\d{1,5})?     # opsiyonel uzantı
        (?!\d)                                    # hemen sonra yeni rakam bloğu gelmesin
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE
)

# --- WAREHOUSE ---
WAREHOUSE_PATTERN = re.compile(
    r"\bwarehouse_\d+\b",
    re.IGNORECASE
)

# --- MATERIAL ---
MATERIAL_PATTERN = re.compile(
    r"\bmaterial\s+[A-Z]{2,6}\d{2,6}\b",
    re.IGNORECASE
)

# --- PLATE (TR + EU + US yaygın şablonların birleşik seti) ---
_TR_PLATES = [
    r"\b\d{2}\s?[A-ZÇĞİÖŞÜ]{1,3}\s?\d{1,4}\b",   # 34 ABC 123, 34AB 1234, 34 A 1234...
    r"\b\d{2}[A-ZÇĞİÖŞÜ]{1,3}\d{1,4}\b",         # 34ABC123 (bitişik)
    r"\b\d{2}\s?[A-ZÇĞİÖŞÜ]\s?\d{1,4}\b",        # 34 A 1234
]
_DE_PLATE = r"\b[A-ZÄÖÜ]{1,3}-[A-ZÄÖÜ]{1,2}\s?\d{1,4}\b"        # DE
_UK_PLATE = r"\b[A-Z]{2}\d{2}\s?[A-Z]{3}\b"                     # UK
_FR_IT_PLATES = [
    r"\b[A-Z]{2}-\d{3}-[A-Z]{2}\b",  # FR
    r"\b[A-Z]{2}\d{3}[A-Z]{2}\b",    # IT
]
_ES_PLATE = r"\b\d{4}\s?[A-Z]{3}\b"                                # ES
_US_PLATES = [
    r"\b[A-Z]{3}[- ]?\d{3,4}\b",     # ABC-1234 / ABC 123
    r"\b\d{1,4}[- ]?[A-Z]{3}\b",     # 123-ABC / 7 ABC
    r"\b\d[A-Z]{3}\d{3}\b",          # 7ABC123 (CA tarzı)
]

_PLATE_REGEX = "|".join([*_TR_PLATES, _DE_PLATE, _UK_PLATE, *_FR_IT_PLATES, _ES_PLATE, *_US_PLATES])
PLATE_PATTERN = re.compile(_PLATE_REGEX, re.IGNORECASE)

TC_KIMLIK_PATTERN = re.compile(
    r"\b[1-9]\d{9}[02468]\b"
)


PATTERNS = {
    "TC_KIMLIK": TC_KIMLIK_PATTERN,
    "EMAIL": EMAIL_PATTERN,
    "PHONE": PHONE_PATTERN,
    "PLATE": PLATE_PATTERN,
    "WAREHOUSE": WAREHOUSE_PATTERN,
    "MATERIAL": MATERIAL_PATTERN,
}
