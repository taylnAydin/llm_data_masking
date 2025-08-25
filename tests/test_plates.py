# tests/test_plates.py
#
# Amaç: PLATE tespit & maskeleme (DB'li, run bazlı deterministik)
# - TR ve uluslararası şablonlar
# - Aynı plaka tekrar geçtiğinde aynı token
# - Test sonunda sadece PLATE kayıtlarını DB'den yazdırır

from collections import defaultdict
import re

from masking.masker import detect_entities, mask_text
from db.vault_repository import add_run, get_mappings_by_run

PLATE_TOKEN_RX = re.compile(r"\{PLATE_\d+\}")

def ci_count(haystack: str, needle: str) -> int:
    if not needle:
        return 0
    return len(re.findall(re.escape(needle), haystack, flags=re.IGNORECASE))

def show_case(i: int, text: str, run_id: str):
    print(f"\n--- [{i}] ---")
    print("Original:", text)

    # DB'li deterministik maskeleme
    masked, pairs = mask_text(text, run_id=run_id)

    # Debug: yalnızca PLATE span'ları
    ents = detect_entities(text)
    plates = [(l, s, e, v) for (l, s, e, v) in ents if l == "PLATE"]

    if not plates:
        print("  (Plaka tespit edilmedi)")
        print("Masked Text:", masked)
        return

    # Aynı plakayı (case-insensitive) grupla
    groups = defaultdict(list)
    for (l, s, e, v) in plates:
        groups[v.lower()].append((l, s, e, v))

    total_plate_tokens = len(PLATE_TOKEN_RX.findall(masked))

    for key, items in groups.items():
        sample_value = items[0][3]
        in_text = ci_count(text, sample_value)
        detected = len(items)
        print(f"  Tespit edilen plaka: {sample_value!r}")
        print(f"    ↳ Metinde {in_text} kez geçti, tespit+maskelenen {detected} kez.")
    print(f"  Toplam üretilen PLATE token sayısı: {total_plate_tokens}")

    # Mapping (sadece PLATE)
    for (orig, tok) in pairs:
        if tok.startswith("{PLATE_"):
            print(f"  {orig!r} -> {tok}")

    print("Masked Text:", masked)

def main():
    # Her çalıştırmada yeni run aç
    run_id = add_run(user_id="test", description="PLATE test run")

    SAMPLES = [
        # --- TR: boşluklu standard ---
        "Aracın plakası 34 ABC 123 servise alındı.",
        "Bugün 06 DEF 456 yolda görüldü.",
        "Plaka numarası 07 KLM 12 teyit edildi.",
        "Plaka kodu: 80 PL 444 raporlandı.",
        "Araç plakası 09 AY 009 içeri girdi.",

        # --- TR: bitişik / kısmi boşluk ---
        "34abc123 parkta bulundu.",
        "Araç 16AA1234 olarak kaydedildi.",
        "Giriş yapan araç: 41AB 987 depoda.",
        "66AA 6666 sistemde listelendi.",
        "10AA1000 teslim edildi.",

        # --- TR: tek/çift harf, farklı konumlar ---
        "Plaka: 35A 1234 giriş yaptı.",
        "Kamyonda 01 GH 1234 vardı.",
        "Plaka => 27 XY 4321.",
        "33 T 3333 için bilet kesildi.",
        "Plaka: 34 TR 0001 tamam.",

        # --- TR: aynı plaka farklı yazımlar ---
        "Araç: 34 abC 123 ve 34 Abc 123 aynı bölgede.",
        "kontrol: 23 tr 1923 ve 23 TR 1923 çift kayıt.",

        # --- TR: konum & noktalama ---
        "34 ABC 123 bugün geldi.",
        "Bugün geldi: 34 ABC 123!",
        "(34 ABC 123) yanlış yere park etmişti.",
        "Son plaka 59 ZZ 987.",

        # --- Aynı plaka birden çok kez ---
        "34 ABC 123 ve 34 ABC 123 tekrar görüldü.",
        "34ABC123; tekrar 34abc123; yine 34AbC123.",

        # --- Bir cümlede birden fazla farklı plaka ---
        "Depoya 06 DEF 456 ve 07 KLM 12 aynı anda giriş yaptı.",
        "Listede 99 ZZ 999, 10AA1000 ve 35A 1234 var.",

        # --- Uzun cümle ---
        ("Gün boyu saha kontrolünde önce 34 ABC 123, sonra 01 GH 1234 ve 27 XY 4321 "
         "tespit edildi; akşam üzeri 66AA 6666 ile 41AB 987 de eklendi."),

        # --- DE / UK / FR / IT / ES / US ---
        "Berlin'de B-MA 1234 park edildi.",
        "M-AB 99 sabah görüldü.",
        "UK format: AB12 CDE depoya girdi.",
        "FR format: AA-123-AA kontrol noktasında.",
        "IT format: AA123AA şehir çıkışında.",
        "ES format: 1234 ABC köprü yakınında.",
        "US: ABC-1234 kırmızı sedan.",
        "US: 123-ABC mavi hatchback.",
        "US (CA-like): 7ABC123 siyah SUV.",
        # case-insensitive for intl
        "uk format: ab12 cde ikinci giriş.",
        "fr format: aa-123-aa tekrar kontrol.",
        "us: abc 1234 ve 123 abc aynı kayıtta.",
    ]

    for i, text in enumerate(SAMPLES, start=1):
        show_case(i, text, run_id)

    # Run sonunda yalnızca PLATE kayıtlarını yazdır
    print("\n--- DB kayıtları (PLATE, current run) ---")
    rows = get_mappings_by_run(run_id)
    has_any = False
    for r in rows:
        if str(r["masked_value"]).startswith("{PLATE_"):
            print(dict(r))
            has_any = True
    if not has_any:
        print("(Kayıt yok)")

if __name__ == "__main__":
    main()