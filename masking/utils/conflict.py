"""
masking/utils/conflict.py
-------------------------

Çakışan span'lar arasında seçim yapmak için yardımcı fonksiyonlar.
Alan (domain) ve kaynak (priority) sıralamasına göre karar verir.
"""

from typing import Dict, List, Tuple

def add_span_nonoverlap(
    acc: List[Tuple[str, int, int, str, int]],
    new_item: Tuple[str, int, int, str, int],
    domain_rank: Dict[str, int]
):
    """
    acc: şimdiki birikmiş span listesi [(label, start, end, value, priority)]
    new_item: eklenecek yeni span
    domain_rank: label -> önem derecesi (küçük rakam daha öncelikli)

    Kural:
      1) Alan (domain) önceliği: düşük sayı daha güçlü
      2) Eşitse kaynak (priority) önceliği: düşük sayı daha güçlü
      3) Eşitse mevcut olanı koru
    """
    nl, ns, ne, nv, np = new_item
    to_del = []
    for i, (ol, os, oe, ov, op) in enumerate(acc):
        # çakışma yoksa devam
        if ne <= os or oe <= ns:
            continue
        # domain karşılaştır
        nd = domain_rank.get(nl, 99)
        od = domain_rank.get(ol, 99)
        if nd < od:
            to_del.append(i)
        elif nd > od:
            return
        else:
            # priority karşılaştır
            if np < op:
                to_del.append(i)
            elif np > op:
                return
            else:
                # tam eşitlikte mevcut olanı koru
                return
    for i in reversed(to_del):
        acc.pop(i)
    acc.append(new_item)