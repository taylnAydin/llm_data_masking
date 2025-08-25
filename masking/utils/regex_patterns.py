# masking/utils/regex_patterns.py

import re

# --- İSİM PATERNLERİ ---
NAME_TITLECASE_RX = re.compile(
    r"(?<!\w)[A-ZÇĞİÖŞÜ][a-zçğıöşü]+ [A-ZÇĞİÖŞÜ][a-zçğıöşü]+(?!\w)"
)
NAME_ALLCAPS_RX = re.compile(
    r"(?<!\w)[A-ZÇĞİÖŞÜ]{2,} [A-ZÇĞİÖŞÜ]{2,}(?!\w)"
)

# --- TARİH PATERNLERİ ---
DATE_RXES = [
    re.compile(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b"),
    re.compile(r"\b(19|20)\d{2}[./-]\d{1,2}[./-]\d{1,2}\b"),
]

DATE_TAIL_PHONE_RX = re.compile(
    r"""
    \b
    (?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}[./-]\d{1,2}[./-]\d{1,2})
    \s+
    (?P<ph>(?:\+?\d{1,3}\s*)?(?:\(?0?\d{2,3}\)?[\s-]?)\d{3}[\s-]?\d{4})
    \b
    """,
    re.VERBOSE,
)

# --- ORG PATERNLERİ ---
ORG_RX_SUFFIX = re.compile(
    r"""
    \b
    (                                   # çekirdek isim bloğu
      [A-ZÇĞİÖŞÜ][\w\.\-&çğıöşü]+
      (?:\s+[A-ZÇĞİÖŞÜ][\w\.\-&çğıöşü]+){0,4}
    )
    \s+
    (A\.Ş\.?|LTD\.?\s*ŞTİ\.?|LTD\.?|ŞTİ\.?)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

ORG_RX_INSTITUTION = re.compile(
    r"""
    \b
    (                                   # çekirdek isim bloğu
      [A-ZÇĞİÖŞÜ][\w\.\-&çğıöşü]+
      (?:\s+[A-ZÇĞİÖŞÜ][\w\.\-&çğıöşü]+){0,4}
    )
    \s+
    (ÜNİVERSİTESİ|BELEDİYESİ|BANKASI|HASTANESİ|
     VAKFI|DERNEĞİ|BÜYÜKŞEHİR|KAYMAKAMLIĞI|MÜDÜRLÜĞÜ)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# --- YARDIMCI PATERNLER ---
PHONE_FIX_RX = re.compile(r"\b444(?:[\s\-]?\d){3,4}\b")
YEAR_RX = re.compile(r"\b(19\d{2}|20\d{2})\b")