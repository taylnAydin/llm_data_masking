# tests/test_names.py
#
# Amaç: İsim tespiti ve maskeleme için geniş kapsamlı örnekler.
# DB'ye (vault.db) run bazlı kayıt yapar ve test sonunda kayıtları yazdırır.

from collections import defaultdict
from masking.masker import detect_entities, mask_text
from db.vault_repository import add_run, get_mappings_by_run


def ci_count(haystack: str, needle: str) -> int:
    """case-insensitive sayım"""
    return haystack.lower().count(needle.lower())


def show_case(i: int, text: str, run_id: str):
    print(f"\n--- [{i}] ---")
    print("Original:", text)

    ents = detect_entities(text)
    persons = [(l, s, e, v) for (l, s, e, v) in ents if l == "PERSON"]

    masked, pairs = mask_text(text, run_id=run_id)

    if not persons:
        print("  (İsim tespit edilmedi)")
        print("Masked Text:", masked)
        return

    groups = defaultdict(list)
    for (l, s, e, v) in persons:
        groups[v.lower()].append((l, s, e, v))

    total_tokens = sum(1 for _, tok in pairs if tok.startswith("{PERSON_"))

    for key, items in groups.items():
        sample = items[0][3]
        in_text = ci_count(text, sample)
        print(f"  Tespit edilen isim: {sample!r}")
        print(f"    ↳ Metinde {in_text} kez geçti, tespit+maskelenen {len(items)} kez.")

    print(f"  Toplam üretilen PERSON token sayısı: {total_tokens}")
    for orig, tok in pairs:
        if tok.startswith("{PERSON_"):
            print(f"  {orig!r} -> {tok}")
    print("Masked Text:", masked)


def main():
    run_id = add_run(user_id="test", description="NAMES test run")

    SAMPLES = [
        "Ayşe bugün raporu teslim etti.",
        "Cem Yılmaz sahnede espri yaptı.",
        "Prof. Dr. Ahmet Demir İstanbul’da konuşma yaptı.",
        "Bugün toplantıya Ali ve Veli katıldı.",
        "AYŞE ve MEHMET aynı projede yer alıyor.",
        "Küçük harfli: ahmet bugün geldi.",
        "Yabancı isim: John Smith Türkiye'ye geldi.",
        "Kısaltmalı: M. Kemal Atatürk Ankara’da konuştu.",
        "İki kez geçen isim: Ali Ali diye bağırdı.",
        "Soyadı tek başına: Aydın açıklama yaptı.",
        "ayşe bugün raporu teslim etti.",
        "john bugün raporu teslim etti.",
        "JOHN bugün raporu teslim etti.",
    ]

    for i, text in enumerate(SAMPLES, start=1):
        show_case(i, text, run_id)

    print("\n--- DB kayıtları (mappings) ---")
    rows = get_mappings_by_run(run_id)
    for r in rows:
        print(dict(r))


if __name__ == "__main__":
    main()