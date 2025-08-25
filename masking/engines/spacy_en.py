"""
masking/engines/spacy_en.py
----------------------------

Bu dosya, İngilizce spaCy modelini (`en_core_web_sm`) yüklemek için kullanılır.
Amaç: İngilizce NER modelini isteğe bağlı (opsiyonel) olarak sağlamak.

Not:
- Model kurulu değilse None döner. Kodun geri kalanı bu duruma göre davranmalıdır.
"""

import spacy

_nlp_en = None
_loaded = False

def get_en_nlp():
    """
    İngilizce spaCy modelini yükler (opsiyonel).
    - İlk çağrıda modeli yüklemeyi dener.
    - Başarısız olursa None döner.
    - Sonraki çağrılarda tekrar yükleme yapmaz (cache).
    """
    global _nlp_en, _loaded
    if not _loaded:
        try:
            _nlp_en = spacy.load("en_core_web_sm")
        except Exception:
            _nlp_en = None
        _loaded = True
    return _nlp_en