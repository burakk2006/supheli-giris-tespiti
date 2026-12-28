"""Proje 13 - Adım 2: Olayları zaman pencerelerine bölüp özellik tablosu üretir.
Girdi : veri.csv  (veri_uret.py çıktısı)
Çıktı : ozellikler.csv  (her satır = bir IP'nin bir penceredeki davranışı)
Özellikler: 6 pencere özelliği + 3 IP geçmişi özelliği (son 24 saat) + 2 hesap bazlı özellik.
Geçmiş özellikleri yalnızca pencereden ÖNCEKİ olaylara bakar, geleceği kullanmaz.
Kullanım: python ozellik_cikar.py [pencere_dakika]     örn: python ozellik_cikar.py 15
"""
import csv, sys
from bisect import bisect_left
from datetime import datetime
from collections import defaultdict, Counter

SIFIR = datetime(2026, 1, 1)
GUN = 24 * 3600

PENCERE_OZ = ["basarisiz_sayi", "yogunluk", "hesap_cesitliligi", "ort_aralik", "min_aralik", "basarisizlik_orani"]
GECMIS_OZ = ["gecmis_basarisiz", "gecmis_hatali_pencere", "gecmis_basarili"]
HESAP_OZ = ["hesap_basarisizlik_orani", "hesap_hata_serisi"]
OZELLIKLER = PENCERE_OZ + GECMIS_OZ + HESAP_OZ

def ozellik_tablosu(olaylar, pencere_dk):
    """olaylar: (datetime, ip, kullanici, "basarisiz"/"basarili", senaryo, etiket) listesi"""
    boy = pencere_dk * 60
    ipler = defaultdict(list)
    for t, ip, kullanici, sonuc, senaryo, etiket in olaylar:
        ipler[ip].append(((t - SIFIR).total_seconds(), kullanici, sonuc == "basarisiz", senaryo, etiket))

    satirlar = []
    for ip in sorted(ipler):
        liste = sorted(ipler[ip], key=lambda o: o[0])
        pencereler = defaultdict(list)
        for o in liste:
            pencereler[int(o[0] // boy)].append(o)

        hata_an, basari_an, hatali_pencere = [], [], []   # bu IP'nin geçmişi (zaman sıralı)
        seri = defaultdict(int)                            # hesap başına son başarılı girişten beri art arda hata
        for p in sorted(pencereler):
            o = pencereler[p]
            hatalar = [x for x in o if x[2]]
            n, toplam, bas = len(hatalar), len(o), p * boy
            farklar = [hatalar[i + 1][0] - hatalar[i][0] for i in range(n - 1)]
            # Eksik değer kuralı: n < 2 ise aralık yok -> pencere uzunluğu (çok seyrek) kabul edilir
            ort_aralik = sum(farklar) / len(farklar) if farklar else boy
            min_aralik = min(farklar) if farklar else boy

            def son24(anlar):                              # pencereden önceki 24 saatte kaç tane var
                return len(anlar) - bisect_left(anlar, bas - GUN)

            hesap = defaultdict(lambda: [0, 0])            # hesap -> [başarısız, toplam]
            en_uzun_seri = 0
            for _, kullanici, hatali, _, _ in o:
                hesap[kullanici][0] += hatali
                hesap[kullanici][1] += 1
                seri[kullanici] = seri[kullanici] + 1 if hatali else 0
                en_uzun_seri = max(en_uzun_seri, seri[kullanici])

            satirlar.append({
                "ip": ip,
                "pencere_baslangic": p * pencere_dk,       # pencerenin başlangıcı (dakika cinsinden)
                "senaryo": Counter(x[3] for x in o).most_common(1)[0][0],
                "etiket": max(x[4] for x in o),            # penceredeki herhangi bir saldırı olayı -> 1
                "basarisiz_sayi": n,
                "yogunluk": round(n / pencere_dk, 3),      # dakikada başarısız giriş
                "hesap_cesitliligi": len({x[1] for x in hatalar}),
                "ort_aralik": round(ort_aralik, 1),
                "min_aralik": round(min_aralik, 1),
                "basarisizlik_orani": round(n / toplam, 3),
                "gecmis_basarisiz": son24(hata_an),
                "gecmis_hatali_pencere": son24(hatali_pencere),
                "gecmis_basarili": son24(basari_an),
                "hesap_basarisizlik_orani": round(max(a / b for a, b in hesap.values()), 3),
                "hesap_hata_serisi": en_uzun_seri,
            })
            # Geçmişe ekleme satır yazıldıktan SONRA yapılır
            hata_an += [x[0] for x in hatalar]
            basari_an += [x[0] for x in o if not x[2]]
            if n == toplam:
                hatali_pencere.append(bas)
    return satirlar

def yaz(dosya, satirlar):
    with open(dosya, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        w.writerows(satirlar)

if __name__ == "__main__":
    dk = int(sys.argv[1]) if len(sys.argv) > 1 else 15     # 5, 15 veya 60
    with open("veri.csv", encoding="utf-8") as f:
        olaylar = [(datetime.strptime(r["zaman"], "%Y-%m-%d %H:%M:%S"), r["ip"], r["kullanici"], r["sonuc"], r["senaryo"], int(r["etiket"]))
                   for r in csv.DictReader(f)]
    satirlar = ozellik_tablosu(olaylar, dk)
    yaz("ozellikler.csv", satirlar)
    print(f"Pencere: {dk} dakika")
    print("Toplam pencere (satır):", len(satirlar))
    print("Etiket dağılımı (0 normal, 1 saldırı):", dict(Counter(s["etiket"] for s in satirlar)))
    print("Senaryo bazında pencere sayısı:", dict(Counter(s["senaryo"] for s in satirlar)))
