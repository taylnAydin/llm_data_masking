"""
ORG (Organization) Maskeleme Testleri
-------------------------------------

Bu dosya, masker.py içindeki ORG maskeleme işlevini test eder.
Amaç: Şirket/kurum adlarının doğru şekilde {ORG_n} ile maskelenip maskelenmediğini görmek.

Çalıştırma:
    python -m tests.test_orgs
"""

import os
import sys

# Proje kökünü import path'e ekle
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from masking.masker import mask_text

def run_tests():
    samples = [
        "Acme Yazılım A.Ş. yeni sürümü yayınladı.",
        "Yıldız Holding basın açıklaması yaptı.",
        "Kadıköy Belediyesi bugün etkinlik düzenledi.",
        "Koç Üniversitesi araştırma sonuçlarını paylaştı.",
        "ABC LTD. ŞTİ. stok güncellemesi yaptı.",
        "Ziraat Bankası kredi duyurusu yayınladı.",
        "Beta Lojistik Ltd. yeni depo açtı.",
        "ASELSAN yeni bir sözleşme imzaladı.",
        "BİM fiyat indirimi duyurdu.",
        "ROKETSAN test atışı yaptı.",
        "Northwind Pazarlama A.Ş. lansman düzenledi.",
        "Acme Yazılım A.Ş. ve Beta Lojistik Ltd. anlaşma yaptı.",
        "Ahmet Yılmaz, Koç Üniversitesi ve Kadıköy Belediyesi ortak etkinliğine katıldı.",
        "Acme Yazılım A.Ş. ile Acme yazılım a.ş. arasında sözleşme.",
        "Kadıköy Belediyesi ve KADIKÖY BELEDİYESİ aynı bildirimde.",
        "ACME 2025 Pazarlama A.Ş. bugün 12345 numaralı siparişi onayladı.",
        "(Acme Yazılım A.Ş.) projeye başladı.",
        "Duyuru: Koç Üniversitesi, yeni program açtı!",
        "koc Holding bugün bilanço açıkladı."
    ]

    for i, text in enumerate(samples, 1):
        masked, mappings = mask_text(text)
        print(f"--- [{i}] ---")
        print(f"Original: {text}")
        if mappings:
            for original, token in mappings:
                print(f"  Tespit edilen ORG: '{original}' -> {token}")
        else:
            print("  (ORG tespit edilmedi)")
        print(f"Masked Text: {masked}\n")

if __name__ == "__main__":
    run_tests()