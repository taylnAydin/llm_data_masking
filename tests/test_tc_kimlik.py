# tests/test_tc.py
#
# Amaç: TC Kimlik No tespiti ve maskeleme testleri
# - Regex ile yakalanıp {TC_KIMLIK_n} olarak maskelenmeli
# - DB'ye run bazlı kayıt edilmeli

from masking.masker import detect_entities, mask_text
from db.vault_repository import add_run, get_mappings_by_run


def show_case(i: int, text: str, run_id: str):
    print(f"\n--- [{i}] ---")
    print("Original:", text)

    ents = detect_entities(text)
    tcs = [(l, s, e, v) for (l, s, e, v) in ents if l == "TC_KIMLIK"]

    masked, pairs = mask_text(text, run_id=run_id)

    if not tcs:
        print("  (TC Kimlik tespit edilmedi)")
        print("Masked Text:", masked)
        return

    for (l, s, e, v) in tcs:
        print(f"  - [{s}:{e}] {l:10s} -> {v!r}")

    print("Masked Text:", masked)
    for orig, tok in pairs:
        if tok.startswith("{TC_KIMLIK_"):
            print(f"  {orig} -> {tok}")

    # Basit doğrulamalar
    assert "{TC_KIMLIK_" in masked, "TC Kimlik yakalandı ama maskede yok!"
    for _, _, _, v in tcs:
        assert v.isdigit() and len(v) == 11, "Geçersiz TC Kimlik yakalandı!"


def main():
    run_id = add_run(user_id="test", description="TC Kimlik test run")

    SAMPLES = [
        "Müşteri TC no: 12345678901 ile kayıt oldu.",
        "TC Kimlik numaram: 10000000146",
        "Vatandaşlık için verilen TCKN: 11111111110",
        # Aynı numara tekrar
        "Tekrar: 12345678901 ve tekrar 12345678901",
        # Metin başı/sonu
        "12345678901 girişte verildi.",
        "Çıkışta ise kimlik numarası 10000000146 idi.",
        # Yanında noktalama
        "Numara: 12345678901, işlem tamam.",
        "(10000000146) TC kaydı oluşturuldu.",
    ]

    for i, text in enumerate(SAMPLES, start=1):
        show_case(i, text, run_id)

    # Run sonu DB kontrolü
    print("\n--- DB kayıtları (mappings) ---")
    rows = get_mappings_by_run(run_id)
    for r in rows:
        print(dict(r))


if __name__ == "__main__":
    main()