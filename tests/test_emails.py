# tests/test_emails.py
#
# Amaç: EMAIL tespiti ve maskeleme için geniş kapsamlı örnekler
# DB'ye (vault.db) run bazlı kayıt yapar ve test sonunda kayıtları yazdırır.

from collections import defaultdict
import re

from masking.masker import detect_entities, mask_text
from db.vault_repository import add_run, get_mappings_by_run


def ci_count(haystack: str, needle: str) -> int:
    """case-insensitive (non-overlapping) sayım."""
    if not needle:
        return 0
    return len(re.findall(re.escape(needle), haystack, flags=re.IGNORECASE))


def show_case(i: int, text: str, run_id: str):
    print(f"\n--- [{i}] ---")
    print("Original:", text)

    # Tespitleri göster (debug amaçlı)
    ents = detect_entities(text)
    emails = [(l, s, e, v) for (l, s, e, v) in ents if l == "EMAIL"]

    # DB'ye yazan maskeleme
    masked, pairs = mask_text(text, run_id=run_id)

    if not emails:
        print("  (Email tespit edilmedi)")
        print("Masked Text:", masked)
        return

    # Aynı e-postayı (case-insensitive) grupla
    groups = defaultdict(list)
    for (l, s, e, v) in emails:
        groups[v.lower()].append((l, s, e, v))

    # Maskede kaç EMAIL token üretildi?
    total_tokens = len(re.findall(r"\{EMAIL_\d+\}", masked))

    for key, items in groups.items():
        sample = items[0][3]
        in_text = ci_count(text, sample)
        print(f"  Tespit edilen email: {sample!r}")
        print(f"    ↳ Metinde {in_text} kez geçti, tespit+maskelenen {len(items)} kez.")

    print(f"  Toplam üretilen EMAIL token sayısı: {total_tokens}")
    # Maskede hangi mappingler uygulanmış görelim (sadece EMAIL)
    for orig, tok in pairs:
        if tok.startswith("{EMAIL_"):
            print(f"  {orig!r} -> {tok}")
    print("Masked Text:", masked)


def main():
    # Her test çalıştırmasında yeni bir run aç
    run_id = add_run(user_id="test", description="EMAIL test run")

    SAMPLES = [
        # Basit
        "Bize info@example.com adresinden ulaşabilirsiniz.",
        "Lütfen support@mycompany.co ile iletişime geçin.",
        # Alt alan adı / farklı TLD
        "Destek: help@eu.shop.example.org üzerinden veriliyor.",
        "Teklif için sales@company.io ya yazın.",
        # Noktalı yerel kısım
        "İlgili kişi: first.last@example.com ile dönüş yapın.",
        # Plus addressing
        "Kayıt e-mail'i: user+news@example.com.",
        "Filtre: taylan.aydin+crm@firma.com.tr kayıt edildi.",
        # Büyük/küçük harf karması
        "GÖNDER: FIRST.LAST@Example.COM",
        # Bir cümlede birden fazla email
        "Sipariş: siparis@firma.com ve iade: iade@firma.com",
        # Aynı email birden çok kez
        "Tekrar: admin@example.com, tekrar admin@example.com.",
        # Alıntı/noktalama etrafı
        "“hr@example.com” adresine özgeçmiş gönderin!",
        "(info@shop.co) aktif.",
        # Sınır/köşe durumları
        "Metinsonu mail: son@bitis.net",
        "Başta: start@first.dev metnin başında.",
        # Uzun cümle (çoklu örnek)
        ("Gün içinde once ops@dc.example.net ile görüştük, ardından "
         "first.last@corp.localtest mektubu geldi; kopyada user+alerts@notify.app vardı."),
        # IDN domain örneği (regex pratikte domain kısmını yakalar)
        "Kenarlık: kullanıcı@örnek.com (IDN domain olabilir).",
        # Tırnak içinde iki email
        "\"a.b@x.y\" ve 'c_d+e@z.io' teyit edildi.",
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
            # sqlite.Row -> dict
            print(dict(r))


if __name__ == "__main__":
    main()