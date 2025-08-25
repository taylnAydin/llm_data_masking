# masking/masker.py
"""
Hibrit PII Maskeleme (TR odaklı) — Orchestrator

Bu dosya sadece boru hattını (pipeline) yönetir:
- Presidio (EMAIL/PHONE + custom) sonuçları
- spaCy TR NER + heuristik düzeltmeler
- Regex fallback'lar (isim, tarih, org ipuçları)
- TC Kimlik regex + checksum doğrulaması
- Çakışma çözümü ve maskeleme token üretimi (DB ile deterministik)

Not: NLP motorları ve yardımcı fonksiyonlar engines/ ve utils/ altına taşınmıştır.
"""

from __future__ import annotations
from typing import List, Tuple, Dict, Optional
import re
import unicodedata

# ---------------- Engines ----------------
from masking.engines.presidio import get_presidio_analyzer, PRESIDIO_TO_LABEL
from masking.engines.spacy_tr import get_tr_nlp  # EN modeli heuristics içinde opsiyonel çağrılır

# ---------------- Utils ----------------
from masking.utils.validators import is_valid_tc, is_false_phone
from masking.utils.regex_patterns import (
    NAME_TITLECASE_RX, NAME_ALLCAPS_RX,
    DATE_RXES, DATE_TAIL_PHONE_RX,
    ORG_RX_SUFFIX, ORG_RX_INSTITUTION,
    PHONE_FIX_RX,
)
from masking.utils.heuristics import (
    promote_single_token_orgs_to_person,
    add_lowercase_person_probes,
    crossfix_person_to_org_with_en,
    has_org_phrase_hint,
    right_neighbor_has_org_hint,
    normalize_spacy_label,
)
from masking.utils.conflict import add_span_nonoverlap
from masking.utils.tokens import (
    token as make_token,
    align_counter_with_existing_token,
    PREEXISTING_TOKEN_RX,
)

# ---------------- Proje içi ----------------
from .patterns import PATTERNS, TC_KIMLIK_PATTERN
from db.vault_repository import get_or_create_mapping


# ============================================================
# Sabitler
# ============================================================
SPACY_MASK_LABELS = {
    "PERSON", "PER", "ORG", "TITLE", "CARDINAL", "DATE", "LANGUAGE",
    "GPE", "LOC", "MONEY", "NORP", "PRODUCT", "TIME",
}

ALLOWED = {
    "PLATE", "EMAIL", "PHONE", "WAREHOUSE", "MATERIAL",
    "NAME", "ORG", "TITLE", "CARDINAL", "DATE", "LANGUAGE",
    "GPE", "LOC", "MONEY", "NORP", "PRODUCT", "TIME", "TC_KIMLIK",
}

# kaynak önceliği (küçük sayı daha güçlü)
PRIORITY = {"presidio": 0, "spacy": 0, "regex": 1}

# domain önceliği (küçük sayı daha güçlü)
# ÖNEMLİ: ORG, NAME'den bir tık güçlü (ORG=5, NAME=6) — org/name çatışmalarını düzeltir.
DOMAIN_RANK = {
    "TC_KIMLIK": 0,
    "PHONE": 1, "EMAIL": 2,
    "PLATE": 3, "WAREHOUSE": 4, "MATERIAL": 4,
    "ORG": 5, "NAME": 6, "TITLE": 7, "CARDINAL": 8, "DATE": 9, "LANGUAGE": 10,
    "GPE": 11, "LOC": 12, "MONEY": 13, "NORP": 14, "PRODUCT": 15, "TIME": 16,
}


# ============================================================
# Yardımcılar (bu dosyaya özgü küçük yardımcılar)
# ============================================================
def _only_digits(s: str) -> str:
    return re.sub(r"\D", "", s or "")

def _normalize_value(label: str, val: Optional[str]) -> str:
    """Mapping anahtarı için normalize et (deterministik token)."""
    if val is None:
        return ""
    v = unicodedata.normalize("NFKC", val)
    v = " ".join(v.strip().split())
    if label in {"PHONE", "TC_KIMLIK"}:
        v = _only_digits(v)
    elif label == "EMAIL":
        v = v.casefold()
    elif label in {"PLATE", "WAREHOUSE", "MATERIAL"}:
        v = v.upper()
    return v


# ============================================================
# Çekirdek: detect_entities
# ============================================================
def detect_entities(text: str) -> List[Tuple[str, int, int, str]]:
    """
    Verilen metindeki varlıkları tespit edip [(label, start, end, value)] döner.
    Çakışmalar DOMAIN_RANK ve PRIORITY kuralları ile çözülür.
    """
    analyzer = get_presidio_analyzer()
    nlp_tr = get_tr_nlp()

    candidates: List[Tuple[str, int, int, str, int]] = []

    # ---------- 1) Presidio (EMAIL/PHONE + custom) ----------
    pres = analyzer.analyze(text=text, language="en")
    for r in pres:
        lab = PRESIDIO_TO_LABEL.get(r.entity_type, r.entity_type)
        if lab in ALLOWED and lab != "NAME":
            val = text[r.start:r.end]
            if lab == "PHONE" and is_false_phone(val):
                continue
            candidates.append((lab, r.start, r.end, val, PRIORITY["presidio"]))

    # 1b) 444'lü özel hatlar (erken ekleme)
    for m in PHONE_FIX_RX.finditer(text):
        val = m.group(0)
        if not is_false_phone(val):
            candidates.append(("PHONE", m.start(), m.end(), val, PRIORITY["presidio"]))

    # 1c) "TARİH + TELEFON" kurtarma
    for m in DATE_TAIL_PHONE_RX.finditer(text):
        s, e = m.span("ph")
        val = text[s:e]
        if not is_false_phone(val):
            candidates.append(("PHONE", s, e, val, PRIORITY["regex"]))

    # ---------- 2) spaCy TR (NER + heuristikler) ----------
    doc = nlp_tr(text)

    # Heuristik düzeltmeler (sıra önemli)
    doc = promote_single_token_orgs_to_person(doc)
    doc = add_lowercase_person_probes(doc)
    doc = crossfix_person_to_org_with_en(doc)  # EN modeli içeriden opsiyonel çağrılır

    for ent in doc.ents:
        if ent.label_ not in SPACY_MASK_LABELS:
            continue

        txt = ent.text.strip()

        # PRODUCT ama sırf rakam / ayraç ise -> CARDINAL
        is_numericish = bool(re.fullmatch(r"[0-9\-\s().]+", txt))
        digits_only = _only_digits(txt)
        if ent.label_ == "PRODUCT" and is_numericish and len(digits_only) >= 6:
            nl = "CARDINAL"
        else:
            nl = normalize_spacy_label(ent.label_)

        # NAME ise kendi metninde veya sağ komşuda ORG ipucu varsa -> ORG
        if nl == "NAME" and (has_org_phrase_hint(txt) or right_neighbor_has_org_hint(doc, ent)):
            nl = "ORG"

        if nl in ALLOWED:
            candidates.append((nl, ent.start_char, ent.end_char, ent.text, PRIORITY["spacy"]))

    # 2b) PROPN-chunk fallback (iki+ ardışık PROPN -> NAME/ORG)
    i = 0
    while i < len(doc):
        if doc[i].pos_ == "PROPN":
            j = i + 1
            while j < len(doc) and doc[j].pos_ == "PROPN":
                j += 1
            if j - i >= 2:
                span = doc[i:j]
                nl = "ORG" if has_org_phrase_hint(span.text) else "NAME"
                candidates.append((nl, span.start_char, span.end_char, span.text, PRIORITY["spacy"]))
            i = j
        else:
            i += 1

    # 2c) ORG regex (şirket sonekleri / kurum adları) — NAME fallback'ten ÖNCE!
    for rx in (ORG_RX_SUFFIX, ORG_RX_INSTITUTION):
        for m in rx.finditer(text):
            candidates.append(("ORG", m.start(), m.end(), m.group(0), PRIORITY["regex"]))

    # 2d) NAME regex fallback
    for m in NAME_TITLECASE_RX.finditer(text):
        candidates.append(("NAME", m.start(), m.end(), m.group(0), PRIORITY["regex"]))
    for m in NAME_ALLCAPS_RX.finditer(text):
        candidates.append(("NAME", m.start(), m.end(), m.group(0), PRIORITY["regex"]))

    # 2e) DATE regex fallback
    for rx in DATE_RXES:
        for m in rx.finditer(text):
            candidates.append(("DATE", m.start(), m.end(), m.group(0), PRIORITY["regex"]))

    # ---------- 3) TC Kimlik (regex + checksum zorunlu) ----------
    for m in TC_KIMLIK_PATTERN.finditer(text):
        val = m.group(0)
        if is_valid_tc(val):
            # PRIORITY'yi en güçlü yapmak için priority=-1 gibi davranıyoruz (domain zaten 0)
            candidates.append(("TC_KIMLIK", m.start(), m.end(), val, -1))

    # ---------- 4) patterns.py (PHONE/PLATE/WAREHOUSE/MATERIAL vs.) ----------
    for lab, rx in PATTERNS.items():
        if lab in ALLOWED and lab not in {"NAME", "TC_KIMLIK"}:
            for m in rx.finditer(text):
                val = m.group(0)
                if lab == "PHONE" and is_false_phone(val):
                    continue
                candidates.append((lab, m.start(), m.end(), val, PRIORITY["regex"]))

    # ---------- 5) Çakışma çözümü + sıralama ----------
    candidates.sort(key=lambda x: (x[1], x[4]))  # (start, priority)
    cleaned: List[Tuple[str, int, int, str, int]] = []
    for item in candidates:
        add_span_nonoverlap(cleaned, item, DOMAIN_RANK)
    cleaned.sort(key=lambda x: x[1])

    # Telefon false positives'ı son kez ele
    cleaned = [(l, s, e, v, p) for (l, s, e, v, p) in cleaned if not (l == "PHONE" and is_false_phone(v))]

    return [(l, s, e, v) for (l, s, e, v, _p) in cleaned]


# ============================================================
# Maskleme
# ============================================================
def mask_text(text: str, run_id: Optional[str] = None):
    """
    Metni maskeler ve (masked_text, [(original, token)]) döner.
    - run_id varsa: DB ile kalıcı eşleme (aynı değer -> aynı token)
    - yoksa: oturum içi deterministik eşleme (normalize edilmiş değere göre)
    """
    ents = detect_entities(text)

    out_parts: List[str] = []
    cursor = 0
    counters: Dict[str, int] = {}
    mappings: List[Tuple[str, str]] = []
    value_map: Dict[Tuple[str, str], str] = {}

    # Metinde önceden var olan {LABEL_n} tokenları için sayaç hizalama
    for m in PREEXISTING_TOKEN_RX.finditer(text):
        lab, idx = m.group(1), int(m.group(2))
        if idx > counters.get(lab, 0):
            counters[lab] = idx

    for label, s, e, val in ents:
        out_parts.append(text[cursor:s])

        if run_id:
            # DB temelli deterministik token
            proposed_idx = counters.get(label, 0) + 1
            proposed_tok = make_token(label, proposed_idx)
            _, tok = get_or_create_mapping(
                run_id=run_id,
                original_value=val,
                proposed_masked_value=proposed_tok,
            )
            # sayaçları DB'den dönen tokene hizala
            align_counter_with_existing_token(counters, label, tok)
            if tok == proposed_tok:
                counters[label] = proposed_idx
        else:
            # Oturum içi deterministik token (normalize edilmiş değere göre)
            norm_key = (label, _normalize_value(label, val))
            tok = value_map.get(norm_key)
            if not tok:
                counters[label] = counters.get(label, 0) + 1
                tok = make_token(label, counters[label])
                value_map[norm_key] = tok

        out_parts.append(tok)
        mappings.append((val, tok))
        cursor = e

    out_parts.append(text[cursor:])
    return "".join(out_parts), mappings