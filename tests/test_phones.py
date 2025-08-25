# tests/test_phones.py
#
# Amaç: PHONE tespit & maskeleme için geniş kapsamlı örnekler
# DB'ye (vault.db) run bazlı kayıt yapar ve test sonunda kayıtları yazdırır.

import re
from collections import defaultdict

from masking.masker import detect_entities, mask_text
from db.vault_repository import add_run, get_mappings_by_run


def count_literal(haystack: str, needle: str) -> int:
    if not needle:
        return 0
    return len(re.findall(re.escape(needle), haystack))


def show_case(i: int, text: str, run_id: str):
    print(f"\n--- [{i}] ---")
    print("Original:", text)

    # Tespitleri göster (debug amaçlı)
    ents = detect_entities(text)
    phones = [(l, s, e, v) for (l, s, e, v) in ents if l == "PHONE"]

    # DB'ye yazan maskeleme
    masked, pairs = mask_text(text, run_id=run_id)

    if not phones:
        print("  (Telefon tespit edilmedi)")
        print("Masked Text:", masked)
        return

    # Aynı telefon değerlerini gruplandır (biçime duyarlı)
    groups = defaultdict(list)
    for (l, s, e, v) in phones:
        groups[v].append((l, s, e, v))

    total_tokens = len(re.findall(r"\{PHONE_\d+\}", masked))

    # Detay
    for key, items in groups.items():
        sample = items[0][3]
        in_text = count_literal(text, sample)
        print(f"  Tespit edilen phone: {sample!r}")
        print(f"    ↳ Metinde {in_text} kez geçti, tespit+maskelenen {len(items)} kez.")
    print(f"  Toplam üretilen PHONE token sayısı: {total_tokens}")

    # Eşleştirmeleri göster (sadece PHONE)
    for orig, tok in pairs:
        if tok.startswith("{PHONE_"):
            print(f"  {orig!r} -> {tok}")

    print("Masked Text:", masked)


def main():
    # Her test çalıştırmasında yeni bir run aç
    run_id = add_run(user_id="test", description="PHONE test run")

    SAMPLES = [
        # --- TR yaygın örnekler ---
        "Bizi +90 532 111 2233 numarasından arayın.",
        "Lütfen 0532 111 2233 ile tekrar deneyin.",
        "(532)111-2233 acil hattı.",
        "+90 (212) 123 45 67 bugün kapalı.",
        "0 212 123 4567 ofis telefonudur.",
        "2121234567 direkt hatta bağlanır.",
        "444 0444 çağrı merkezi.",
        "0850 222 0 222 bilgi hattı.",
        "Tel: +90-212-555-0199",
        "Fax: 0212-555-0199",
        "Arayın: 5321112233",
        "+90 312 123 4567 ext. 123",
        "(0312)1234567",
        "Ara: 0(312)123 45 67",
        # --- Uluslararası ---
        "Yurtdışı: +1 415 555 2671",
        "Yurtdışı: +49 30 901820",
        # --- Tekrar & çoklu ---
        "Tekrar: 0532 111 2233, 0532 111 2233",
        "Birden fazla: 212 555 0199 ve 444 1 444",
        # --- Konum çeşitleri ---
        "Başta: 0212 999 8877 çağrı",
        "Sonda bitti 0212 333 2211",
        "Parantez: (0212) 333-2211",
        "Karma: +90(532)111 22 33; 0 212-555-0199",
        # --- Çağrı merkezi varyasyonları ---
        "Özel servis: 4441234",
        "0850 222 2222 ve 444 0 444 birlikte listelendi.",
    ]

    for i, text in enumerate(SAMPLES, start=1):
        show_case(i, text, run_id)

    # Run sonu: DB kayıtlarını yazdır
    print("\n--- DB kayıtları (mappings) ---")
    rows = get_mappings_by_run(run_id)
    if not rows:
        print("(Kayıt yok)")
    else:
        for r in rows:
            print(dict(r))


if __name__ == "__main__":
    main()