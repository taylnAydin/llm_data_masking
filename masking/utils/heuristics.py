# masking/utils/heuristics.py
# ------------------------------------------------------------
# Heuristik düzeltmeler ve ipucu fonksiyonları:
# - ORG ipuçları (sonek listesi, metin/komşu tarama)
# - spaCy entity fix'ler (tek-token ORG->PERSON, lowercase person probe, EN cross-fix)
# - NAME/ORG normalizasyon yardımcıları
# ------------------------------------------------------------

from __future__ import annotations
from functools import lru_cache
import re

from ..engines.spacy_tr import get_tr_nlp
from ..engines.spacy_en import get_en_nlp

# ------------------------------------------------------------
# ORG ipuçları
# ------------------------------------------------------------
ORG_PHRASE_HINTS = (
    "HOLDING", "HOLDİNG",
    "A.Ş", "A.Ş.", "AŞ", "ŞTİ", "ŞTİ.", "LTD", "LTD.", "LTD. ŞTİ.",
    "ANONİM", "ANONİM ŞİRKET",
    "SANAYİ", "TİCARET", "PAZARLAMA", "İNŞAAT", "OTOMOTİV",
    "LOJİSTİK", "KOLEJİ", "HASTANESİ",
    "ÜNİVERSİTESİ", "BELEDİYESİ", "BÜYÜKŞEHİR",
    "KAYMAKAMLIĞI", "MÜDÜRLÜĞÜ", "BANKASI", "VAKFI", "DERNEĞİ"
)

def has_org_phrase_hint(text: str) -> bool:
    """Metinde ORG ipuçlarından biri var mı? (case-insensitive)"""
    up = (text or "").upper()
    return any(h in up for h in ORG_PHRASE_HINTS)

def looks_like_org_text(text: str) -> bool:
    """Kısa bir metin doğrudan kurum gibi mi görünüyor?"""
    return has_org_phrase_hint(text or "")

def is_allcaps_word(text: str) -> bool:
    """Tamamı harf ve ALLCAPS bir kelime mi? (örn. ASELSAN)"""
    t = text or ""
    return t.isalpha() and t.isupper() and len(t) >= 2

def normalize_spacy_label(lbl: str) -> str:
    """spaCy label normalizasyonu: PERSON/PER => NAME"""
    return "NAME" if lbl in ("PERSON", "PER") else lbl

# ------------------------------------------------------------
# Küçük yardımcılar
# ------------------------------------------------------------
def _overlaps(a_s: int, a_e: int, b_s: int, b_e: int) -> bool:
    """Span çakışması var mı?"""
    return not (a_e <= b_s or b_e <= a_s)

def _is_ascii_alpha(s: str) -> bool:
    try:
        s.encode("ascii")
        return s.isalpha()
    except Exception:
        return False

@lru_cache(maxsize=4096)
def probe_is_person(txt: str) -> bool:
    """
    TR NER ile kısa metnin kişi olma olasılığına bak.
    Çok çağrıldığı için LRU cache ile hızlandırılır.
    """
    nlp_tr = get_tr_nlp()
    d = nlp_tr(txt)
    return any(e.label_ in ("PERSON", "PER") for e in d.ents)

# ------------------------------------------------------------
# spaCy entity fixer'lar
# ------------------------------------------------------------
def promote_single_token_orgs_to_person(doc):
    """
    Tek-token ORG'ları gerektiğinde PERSON'a terfi et.
    - Kurum ipucu YOKSA ve TR model PERSON sondajı pozitifse PERSON yap.
    """
    new = []
    for ent in doc.ents:
        if ent.label_ == "ORG" and len(ent) == 1:
            txt = ent.text
            if not looks_like_org_text(txt) and probe_is_person(txt.title()):
                fixed = doc.char_span(ent.start_char, ent.end_char, label="PERSON", alignment_mode="contract")
                if fixed:
                    new.append(fixed)
                    continue
        new.append(ent)
    doc.ents = tuple(new)
    return doc

def crossfix_person_to_org_with_en(doc):
    """
    Tek-token PERSON'u EN NER ile ORG'a çevir (örn. 'Apple').
    - ASCII değilse veya ALLCAPS ise dokunma (TR özel durumlar).
    """
    nlp_en = get_en_nlp()
    if not nlp_en:
        return doc

    new = []
    for ent in doc.ents:
        if ent.label_ in ("PERSON", "PER") and len(ent) == 1:
            txt = ent.text
            if not _is_ascii_alpha(txt) or is_allcaps_word(txt):
                new.append(ent)
                continue
            d_en = nlp_en(txt)
            labels = {e.label_ for e in d_en.ents}
            if "ORG" in labels and "PERSON" not in labels:
                fixed = doc.char_span(ent.start_char, ent.end_char, label="ORG", alignment_mode="contract")
                if fixed:
                    new.append(fixed)
                    continue
        new.append(ent)
    doc.ents = tuple(new)
    return doc

def add_lowercase_person_probes(doc, max_probes: int = 60):
    """
    Küçük harfli kişi adaylarını (tek/çift kelime) sınırlı sayıda sondajla ekle.
    Çakışmaları en uzun span'ı koruyarak temizler.
    """
    new_ents = list(doc.ents)

    def titlecase(tok) -> str:
        t = tok.text
        return t[:1].upper() + t[1:].lower()

    i, N = 0, len(doc)
    budget = max_probes
    while i < N and budget > 0:
        t1 = doc[i]
        # unigram
        if t1.is_alpha and t1.text.islower() and len(t1.text) >= 3:
            s, e = t1.idx, t1.idx + len(t1.text)
            if not any(_overlaps(s, e, en.start_char, en.end_char) for en in new_ents):
                if probe_is_person(titlecase(t1)):
                    span = doc.char_span(s, e, label="PERSON", alignment_mode="contract")
                    if span:
                        new_ents.append(span)
                    budget -= 1
        # bigram
        if i + 1 < N and budget > 0:
            t2 = doc[i + 1]
            if (t1.is_alpha and t2.is_alpha and t1.text.islower() and t2.text.islower()
                and len(t1.text) >= 3 and len(t2.text) >= 3):
                s, e = t1.idx, t2.idx + len(t2.text)
                if not any(_overlaps(s, e, en.start_char, en.end_char) for en in new_ents):
                    probe = f"{titlecase(t1)} {titlecase(t2)}"
                    if probe_is_person(probe):
                        span = doc.char_span(s, e, label="PERSON", alignment_mode="contract")
                        if span:
                            new_ents.append(span)
                        budget -= 1
        i += 1

    if new_ents:
        new_ents.sort(key=lambda x: (-(x.end_char - x.start_char), x.start_char))
        dedup = []
        for ent in new_ents:
            if any(_overlaps(ent.start_char, ent.end_char, d.start_char, d.end_char) for d in dedup):
                continue
            dedup.append(ent)
        dedup.sort(key=lambda x: x.start_char)
        doc.ents = tuple(dedup)
    return doc

# ------------------------------------------------------------
# Komşu tarama + sağa genişletme
# ------------------------------------------------------------
def right_neighbor_has_org_hint(doc, ent, lookahead: int = 4) -> bool:
    """
    Entitenin hemen sağındaki 1-4 token içinde kurum ipucu var mı?
    """
    # ent.end_char'dan sonraki ilk token index'ini bul
    start_idx = None
    for t in doc:
        if t.idx >= ent.end_char:
            start_idx = t.i
            break
    if start_idx is None:
        return False

    end_idx = min(start_idx + lookahead, len(doc))
    tail_txt = "".join(tok.text_with_ws for tok in doc[start_idx:end_idx])
    return has_org_phrase_hint(tail_txt)

def extend_name_with_right_org_suffix(doc, text: str):
    """
    PERSON/NAME/ORG span'larını, sağındaki ORG sonekiyle (A.Ş., Ltd., ŞTİ., Üniversitesİ, Belediyesİ, …)
    tek bir ORG span'ına genişletir.
    """
    SUFFIXES = [
        r"A\.Ş\.?", r"LTD\.?\s*ŞTİ\.?", r"LTD\.?", r"ŞTİ\.?",
        r"ÜNİVERSİTESİ", r"BELEDİYESİ", r"BANKASI", r"HASTANESİ",
        r"VAKFI", r"DERNEĞİ", r"BÜYÜKŞEHİR", r"KAYMAKAMLIĞI", r"MÜDÜRLÜĞÜ",
        r"HOLDİNG", r"HOLDING", r"SANAYİ", r"TİCARET", r"PAZARLAMA",
        r"LOJİSTİK", r"İNŞAAT"
    ]
    suf_rx = re.compile(
        r"^(?:\s*[,()\-–—]*\s*)(" + "|".join(SUFFIXES) + r")\b",
        re.IGNORECASE
    )

    new_ents = []
    i = 0
    while i < len(doc.ents):
        ent = doc.ents[i]
        lbl = ent.label_
        if lbl in ("PERSON", "PER", "ORG", "NAME"):
            tail = text[ent.end_char:]
            m = suf_rx.match(tail)
            if m:
                suf_end = ent.end_char + m.end(1)
                span = doc.char_span(ent.start_char, suf_end, label="ORG", alignment_mode="contract")
                if span:
                    new_ents.append(span)
                    i += 1
                    continue
        new_ents.append(ent)
        i += 1

    # Çakışmaları temizle: en uzun span'ı koru
    new_ents.sort(key=lambda x: (-(x.end_char - x.start_char), x.start_char))
    dedup = []
    for e in new_ents:
        if any(not (e.end_char <= d.start_char or d.end_char <= e.start_char) for d in dedup):
            continue
        dedup.append(e)
    dedup.sort(key=lambda x: x.start_char)
    doc.ents = tuple(dedup)
    return doc