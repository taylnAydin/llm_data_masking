"""
masking/utils/heuristics.py
---------------------------

Heuristik düzeltmeler ve ipucu fonksiyonları:
- ORG ipuçları (sonek listesi, metin içinde ipucu arama)
- spaCy entity fix'ler (ORG->PERSON terfisi, lowercase person probe, EN cross-fix)
- Komşu token'larda kurum ipucu arama
"""

from functools import lru_cache

from .regex_patterns import PHONE_FIX_RX  # gerekirse
from ..engines.spacy_tr import get_tr_nlp
from ..engines.spacy_en import get_en_nlp

# ORG ipucu kelimeleri (tamamı UPPER ile kontrol edilir)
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
    """Metinde ORG ipuçlarından biri var mı?"""
    up = (text or "").upper()
    return any(h in up for h in ORG_PHRASE_HINTS)

def looks_like_org_text(text: str) -> bool:
    """Kısa metin doğrudan kurum gibi mi görünüyor? (sonek/ipucu içeriyorsa)"""
    return has_org_phrase_hint(text or "")

def is_allcaps_word(text: str) -> bool:
    """Tamamı harf olan ve ALLCAPS yazılmış kısa kelime mi?"""
    t = text or ""
    return t.isalpha() and t.isupper() and len(t) >= 2

@lru_cache(maxsize=4096)
def probe_is_person(txt: str) -> bool:
    """
    Türkçe NER ile kısa metnin kişi olma olasılığına bak.
    Çok sık çağrıldığı için LRU cache ile hızlandırılır.
    """
    nlp_tr = get_tr_nlp()
    d = nlp_tr(txt)
    return any(e.label_ in ("PERSON", "PER") for e in d.ents)

def _overlaps(a_s: int, a_e: int, b_s: int, b_e: int) -> bool:
    """Karşılıklı örtüşme var mı?"""
    return not (a_e <= b_s or b_e <= a_s)

def promote_single_token_orgs_to_person(doc):
    """
    Tek-token ORG'ları (örn. 'ACME') gerektiğinde PERSON'a terfi et.
    - Kurum ipucu YOKSA ve TR model PERSON sondajı pozitifse PERSON yap.
    """
    new = []
    for ent in doc.ents:
        if ent.label_ == "ORG" and len(ent) == 1:
            txt = ent.text
            if not looks_like_org_text(txt):
                if probe_is_person(txt.title()):
                    fixed = doc.char_span(ent.start_char, ent.end_char, label="PERSON", alignment_mode="contract")
                    if fixed:
                        new.append(fixed)
                        continue
        new.append(ent)
    doc.ents = tuple(new)
    return doc

def _is_ascii_alpha(s: str) -> bool:
    try:
        s.encode("ascii")
        return s.isalpha()
    except Exception:
        return False

def crossfix_person_to_org_with_en(doc):
    """
    Tek-token PERSON'u İngilizce NER ile ORG'a çevir (örn. 'Apple').
    - ASCII değilse veya ALLCAPS ise bulaşma (Türkçe özel durumlar)
    """
    nlp_en = get_en_nlp()
    if not nlp_en:
        return doc
    new = []
    for ent in doc.ents:
        if ent.label_ in ("PERSON", "PER") and len(ent) == 1:
            txt = ent.text
            if not _is_ascii_alpha(txt) or is_allcaps_word(txt):
                new.append(ent); continue
            d_en = nlp_en(txt)
            labels = {e.label_ for e in d_en.ents}
            if "ORG" in labels and "PERSON" not in labels:
                fixed = doc.char_span(ent.start_char, ent.end_char, label="ORG", alignment_mode="contract")
                if fixed:
                    new.append(fixed); continue
        new.append(ent)
    doc.ents = tuple(new)
    return doc

def add_lowercase_person_probes(doc, max_probes: int = 60):
    """
    Küçük harfli kişi adaylarını (tek/çift kelime) sınırlı sayıda sonda.
    - Çakışmayı engelle, en uzun span'ı koru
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
        # en uzun span'ı koru, çakışanları at
        new_ents.sort(key=lambda x: (-(x.end_char - x.start_char), x.start_char))
        dedup = []
        for ent in new_ents:
            if any(_overlaps(ent.start_char, ent.end_char, d.start_char, d.end_char) for d in dedup):
                continue
            dedup.append(ent)
        dedup.sort(key=lambda x: x.start_char)
        doc.ents = tuple(dedup)
    return doc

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
    tail_txt = "".join(doc[i].text_with_ws for i in range(start_idx, end_idx))
    return has_org_phrase_hint(tail_txt)

def normalize_spacy_label(lbl: str) -> str:
    """spaCy label normalizasyonu: PERSON/PER => NAME"""
    return "NAME" if lbl in ("PERSON", "PER") else lbl