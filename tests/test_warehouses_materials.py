# Amaç: WAREHOUSE/MATERIAL tespiti & maskeleme (DB'li, run bazlı deterministik)
# - Aynı run içinde aynı değer -> aynı {LABEL_i} token
# - Test sonunda sadece WAREHOUSE/MATERIAL kayıtlarını DB'den gösterir

from collections import defaultdict
import re

from masking.masker import detect_entities, mask_text
from db.vault_repository import add_run, get_mappings_by_run

TARGET_LABELS = {"WAREHOUSE", "MATERIAL"}
WH_TOKEN_RX = re.compile(r"\{WAREHOUSE_\d+\}")
MAT_TOKEN_RX = re.compile(r"\{MATERIAL_\d+\}")

CASES = [
    # --- WAREHOUSE ---
    "Depo kodu: warehouse_1234 sevk edildi.",
    "İade için Warehouse_98765 ile ilgilenin.",
    "Birden fazla: warehouse_1, warehouse_2 ve warehouse_3.",
    "Parantez: (warehouse_42) kapandı.",
    "Tekrar: warehouse_7 ve tekrar warehouse_7 bildirildi.",

    # --- MATERIAL ---
    "Material AB12 sevkiyatında gecikme.",
    "MATERIAL ZX9999 kritik stokta.",
    "Cümle sonunda material TT0001.",
    "Karma: material ABC123 ve warehouse_55 birlikte geçti.",
    "Tekrar: material AA10, material AA10; sonra warehouse_9.",

    # --- Negatif / karışık ---
    "Yanlış formatlar: warehouse_ ve material ABC (tespit edilmemeli).",
    "Çakışma testi: material TR12 ve 0212 555 0199 aynı satırda.",
    "Plate ile karışmasın: material DE12 ve B-MA 123 aynı paragrafta.",
]

def ci_count(haystack: str, needle: str) -> int:
    if not needle:
        return 0
    return len(re.findall(re.escape(needle), haystack, flags=re.IGNORECASE))

def show_case(i: int, text: str, run_id: str):
    print(f"\n--- [{i}] ---")
    print("Original:", text)

    # DB'li deterministik maskeleme
    masked, pairs = mask_text(text, run_id=run_id)

    # Debug: sadece WAREHOUSE/MATERIAL span'larını çıkar
    ents = detect_entities(text)
    filtered = [(l, s, e, v) for (l, s, e, v) in ents if l in TARGET_LABELS]

    if not filtered:
        print("  (WAREHOUSE/MATERIAL tespit edilmedi)")
        print("Masked Text:", masked)
        return

    # Aynı değeri case-insensitive gruplandır (daha okunaklı rapor için)
    groups = defaultdict(list)
    for (l, s, e, v) in filtered:
        groups[(l, v.lower())].append((l, s, e, v))

    # Toplam token sayıları
    total_wh = len(WH_TOKEN_RX.findall(masked))
    total_mat = len(MAT_TOKEN_RX.findall(masked))

    # Detay yazdır
    for (label, key), items in groups.items():
        sample = items[0][3]
        in_text = ci_count(text, sample)
        print(f"  Tespit edilen {label.lower()}: {sample!r}")
        print(f"    ↳ Metinde {in_text} kez geçti, tespit+maskelenen {len(items)} kez.")

    # Mapping’lerden bu case’te üretilenleri göster
    for (orig, tok) in pairs:
        if tok.startswith("{WAREHOUSE_") or tok.startswith("{MATERIAL_"):
            print(f"  {orig!r} -> {tok}")

    print(f"  Toplam üretilen WAREHOUSE token: {total_wh} | MATERIAL token: {total_mat}")
    print("Masked Text:", masked)

def main():
    # Her çalıştırmada yeni run oluştur
    run_id = add_run(user_id="test", description="WAREHOUSE/MATERIAL test run")

    for i, text in enumerate(CASES, start=1):
        show_case(i, text, run_id)

    # Run sonu: sadece WAREHOUSE/MATERIAL kayıtlarını yazdır
    print("\n--- DB kayıtları (WAREHOUSE/MATERIAL, current run) ---")
    rows = get_mappings_by_run(run_id)
    any_row = False
    for r in rows:
        mv = str(r["masked_value"])
        if mv.startswith("{WAREHOUSE_") or mv.startswith("{MATERIAL_"):
            print(dict(r))
            any_row = True
    if not any_row:
        print("(Kayıt yok)")

if __name__ == "__main__":
    main()