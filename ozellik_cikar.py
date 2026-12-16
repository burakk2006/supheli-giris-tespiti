"""Proje 13 - Adım 2: Olayları zaman pencerelerine bölüp özellik tablosu üretir.
Girdi : veri.csv  (veri_uret.py çıktısı)
Çıktı : ozellikler.csv  (her satır = bir IP'nin bir penceredeki davranışı)
Kullanım: python ozellik_cikar.py [pencere_dakika]     örn: python ozellik_cikar.py 15
"""
import csv, sys
from datetime import datetime
from collections import defaultdict, Counter

PENCERE_DK = int(sys.argv[1]) if len(sys.argv) > 1 else 15   # 5, 15 veya 60
SIFIR = datetime(2026, 1, 1)

def pencere_no(t):
    return int((t - SIFIR).total_seconds() // (PENCERE_DK * 60))

# 1) Olayları (ip, pencere) gruplarına ayır
gruplar = defaultdict(list)
with open("veri.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        t = datetime.strptime(r["zaman"], "%Y-%m-%d %H:%M:%S")
        gruplar[(r["ip"], pencere_no(t))].append(
            (t, r["kullanici"], r["sonuc"], r["senaryo"], int(r["etiket"])))

# 2) Her grup için özellikleri hesapla
satirlar = []
for (ip, p), olaylar in sorted(gruplar.items()):
    basarisiz = sorted(o for o in olaylar if o[2] == "basarisiz")
    toplam = len(olaylar)
    n = len(basarisiz)
    zamanlar = [o[0] for o in basarisiz]
    farklar = [(zamanlar[i + 1] - zamanlar[i]).total_seconds() for i in range(n - 1)]
    # Eksik değer kuralı: n < 2 ise aralık yok -> pencere uzunluğu (çok seyrek) kabul edilir
    ort_aralik = sum(farklar) / len(farklar) if farklar else PENCERE_DK * 60
    min_aralik = min(farklar) if farklar else PENCERE_DK * 60
    etiket = max(o[4] for o in olaylar)                  # penceredeki herhangi bir saldırı olayı -> 1
    senaryo = Counter(o[3] for o in olaylar).most_common(1)[0][0]
    satirlar.append({
        "ip": ip,
        "pencere_baslangic": p * PENCERE_DK,  # pencerenin başlangıcı (dakika cinsinden)
        "senaryo": senaryo,
        "etiket": etiket,
        "basarisiz_sayi": n,
        "yogunluk": round(n / PENCERE_DK, 3),               # dakikada başarısız giriş
        "hesap_cesitliligi": len({o[1] for o in basarisiz}),
        "ort_aralik": round(ort_aralik, 1),
        "min_aralik": round(min_aralik, 1),
        "basarisizlik_orani": round(n / toplam, 3),
    })

with open("ozellikler.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
    w.writeheader()
    w.writerows(satirlar)

print(f"Pencere: {PENCERE_DK} dakika")
print("Toplam pencere (satır):", len(satirlar))
print("Etiket dağılımı (0 normal, 1 saldırı):", dict(Counter(s["etiket"] for s in satirlar)))
print("Senaryo bazında pencere sayısı:", dict(Counter(s["senaryo"] for s in satirlar)))
print("\nÖrnek satırlar (her senaryodan biri):")
goruldu = set()
for s in satirlar:
    if s["senaryo"] not in goruldu and s["basarisiz_sayi"] > 0:
        goruldu.add(s["senaryo"])
        print({k: s[k] for k in ("senaryo", "etiket", "basarisiz_sayi", "yogunluk",
                                   "hesap_cesitliligi", "ort_aralik", "min_aralik", "basarisizlik_orani")})
