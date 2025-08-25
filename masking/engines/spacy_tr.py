"""
masking/engines/spacy_tr.py
----------------------------

Bu dosya, Türkçe spaCy modelini (`tr_core_news_trf`) yüklemek ve paylaşmak için bir yardımcıdır.
Amaç: masker.py içinde model yükleme kodlarını tekrar etmeyelim, sadece bu dosyadan çağırarak nlp nesnesini kullanalım.

Not:
- Model HuggingFace üzerinden yüklenir. Eğer kurulu değilse pip ile indirilmelidir:
  pip install https://huggingface.co/turkish-nlp-suite/tr_core_news_trf/resolve/main/tr_core_news_trf-1.0-py3-none-any.whl
"""

import tr_core_news_trf

_nlp_tr = None  # Tek seferlik cache (singleton gibi çalışacak)

def get_tr_nlp():
    """
    Türkçe spaCy modelini yükler ve döner.
    Model yalnızca ilk çağrıda yüklenir, sonraki çağrılarda cache'den alınır.
    """
    global _nlp_tr
    if _nlp_tr is None:
        _nlp_tr = tr_core_news_trf.load()
    return _nlp_tr