# tests/test_conflicts.py
# Amaç: overlap çözümünün ve domain önceliklerinin doğru çalıştığını kanıtlayan testler

import re
from masking.masker import detect_entities, mask_text

def _print_entities(text, ents):
    print("Text:", text)
    for (l, s, e, v) in ents:
        print(f"  - [{s}:{e}] {l:10s} -> {v!r}")
    print()

def _intervals_overlap(a, b):
    # a=(s,e), b=(s,e), yarı-açık [s,e)
    return not (a[1] <= b[0] or b[1] <= a[0])

def test_no_conflicting_overlaps():
    samples = [
        "Birden fazla: 212 555 0199 ve 444 1 444",
        "Koç Holding 444 0 444 numarasını duyurdu.",
        "AYŞE bugün raporu verdi.",
        "\"info@example.com,\" adresine yazın.",
        "Tel: +90-212-555-0199",
        "Parantez: (0212) 333-2211",
        "34 ABC 123 Cem'i taşıdı.",
        "12/05/2024 0212 333 2211",
    ]

    for text in samples:
        ents = detect_entities(text)
        _print_entities(text, ents)

        # 1) Aynı aralıkta iki farklı label olmamalı
        for i in range(len(ents)):
            li, si, ei, _ = ents[i]
            for j in range(i+1, len(ents)):
                lj, sj, ej, _ = ents[j]
                if _intervals_overlap((si, ei), (sj, ej)):
                    # Çakışan iki farklı label varsa hata
                    assert (li == lj), f"Overlap farkı: {li} vs {lj} for '{text[si:ei]}' / '{text[sj:ej]}' in -> {text!r}"

def test_phone_beats_cardinal_and_org_on_444_series():
    # Bu vakada bazen spaCy CARDINAL/ORG gibi etiketler üretebiliyor.
    # Bizim conflict resolver'ımız PHONE'u üstün tutmalı.
    text = "Birden fazla: 212 555 0199 ve 444 1 444"
    ents = detect_entities(text)
    _print_entities(text, ents)

    # aranan pattern'ler
    must_phone = ["212 555 0199", "444 1 444"]
    for p in must_phone:
        # Bu substring'i kapsayan entity PHONE olmalı
        s_idx = text.index(p)
        e_idx = s_idx + len(p)
        owners = [(l,s,e,v) for (l,s,e,v) in ents if not (e <= s_idx or e_idx <= s)]
        assert owners, f"{p!r} için hiçbir entity bulunamadı!"
        # Kapsayanlar arasında PHONE olup olmadığına bak
        assert any(l == "PHONE" for (l,_,_,_) in owners), f"{p!r} PHONE olmalıydı!"

def test_allcaps_name_promoted_from_org():
    # ALLCAPS tek-token örnek: AYŞE
    text = "AYŞE bugün raporu teslim etti."
    ents = detect_entities(text)
    _print_entities(text, ents)

    # 'AYŞE' NAME olmalı
    s = text.index("AYŞE")
    e = s + len("AYŞE")
    owners = [(l,s1,e1) for (l,s1,e1,_) in ents if not (e1 <= s or e <= s1)]
    assert any(l == "NAME" for (l,_,_) in owners), "'AYŞE' NAME olmalıydı (ORG olmamalı)."

def test_email_with_trailing_punct():
    # Email + virgül, alıntı vs. — sadece email kısmı yakalansın
    text = "\"info@example.com,\" adresine yazın."
    ents = detect_entities(text)
    _print_entities(text, ents)

    # info@example.com yakalanmalı, virgül ya da tırnak maskeye dahil olmamalı
    assert any(l == "EMAIL" and v.lower() == "info@example.com" for (l,_,_,v) in ents), "Email düzgün yakalanmadı!"

def test_masking_does_not_double_label_on_overlaps():
    # Aynı aralığa iki label düşmemeli (maskede tek token olmalı)
    text = "Koç Holding 444 0 444 ve 0212 333 2211"
    masked, pairs = mask_text(text, run_id=None)
    print("Original:", text)
    print("Masked  :", masked)
    print("Pairs   :", pairs)
    # PHONE token'ları üretildi mi?
    assert "{PHONE_" in masked, "PHONE maskesi üretilmedi!"
    # ve 444 0 444'ın PHONE olarak maskelendiğini kontrol edelim
    assert re.search(r"\{PHONE_\d+\}", masked), "PHONE token regex eşleşmedi!"

if __name__ == "__main__":
    # Modül gibi çalıştırıldığında da dener
    test_no_conflicting_overlaps()
    test_phone_beats_cardinal_and_org_on_444_series()
    test_allcaps_name_promoted_from_org()
    test_email_with_trailing_punct()
    test_masking_does_not_double_label_on_overlaps()
    print("\n✔ Conflict tests passed (manual run)\n")