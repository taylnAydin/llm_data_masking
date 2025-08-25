"""
masking/utils/tokens.py
-----------------------

Token üretimi ve mevcut token indeksleriyle sayaç hizalama yardımcıları.
"""

import re
from typing import Dict

# Metin içinde {LABEL_n} tokenları varsa onları yakalamak için:
PREEXISTING_TOKEN_RX = re.compile(r"\{([A-Z_]+)_(\d+)\}")

# Label -> idx ayıklama regex cache'i
_IDX_RX_CACHE: Dict[str, re.Pattern] = {}

def token(label: str, idx: int) -> str:
    """Standart token formatı: {LABEL_n}"""
    return f"{{{label}_{idx}}}"

def label_idx_rx(label: str) -> re.Pattern:
    """
    Bir LABEL için "{LABEL_(\d+)}" regex'ini cache'leyip döner.
    """
    p = _IDX_RX_CACHE.get(label)
    if not p:
        p = re.compile(r"\{" + re.escape(label) + r"_(\d+)\}")
        _IDX_RX_CACHE[label] = p
    return p

def align_counter_with_existing_token(counters: Dict[str, int], label: str, tok: str) -> None:
    """
    DB’den dönen veya metinde mevcut bir token, sayaçtan ileri ise sayacı ona hizala.
    """
    m = label_idx_rx(label).match(tok or "")
    if m:
        k = int(m.group(1))
        if k > counters.get(label, 0):
            counters[label] = k