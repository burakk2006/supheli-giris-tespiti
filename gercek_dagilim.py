"""Proje 13 - Adım 5a: Gerçek logda saldırgan IP'lerin davranış dağılımını çıkarır.
Amaç: veri_uret.py'deki tahmini sayıları (deneme sayısı, aralık, hesap sayısı) gerçeğe göre ayarlamak.
Kullanım: python gercek_dagilim.py SSH.log
"""
import sys
from datetime import datetime
from collections import defaultdict
from log_analiz import parse

# Logda yıl yok. Kayıtlar kronolojik olduğundan ay küçülünce (Aralık -> Ocak) yılı 1 artırıyoruz;
# böylece yıl dönümündeki kayıtlar arası süre yanlışlıkla ~1 yıl çıkmaz.
yil, onceki_ay = 2017, 0
def zaman(z):
    global yil, onceki_ay
    d = datetime.strptime("2001 " + " ".join(z.split()), "%Y %b %d %H:%M:%S")
    if d.month < onceki_ay:
        yil += 1
    onceki_ay = d.month
    return d.replace(year=yil)

def yuzdelik(liste, p):
    liste = sorted(liste)
    return liste[min(len(liste) - 1, int(p / 100 * len(liste)))]

kayitlar = [k for k in parse(sys.argv[1]) if k[3] == "failed_password"]
ip_zaman = defaultdict(list)
ip_hesap = defaultdict(set)
for z, kullanici, ip, sonuc in kayitlar:
    ip_zaman[ip].append(zaman(z))
    ip_hesap[ip].add(kullanici)

sayi, sure_dk, ort_aralik, hesap = [], [], [], []
for ip, zl in ip_zaman.items():
    zl.sort()
    sayi.append(len(zl))
    hesap.append(len(ip_hesap[ip]))
    sure_dk.append((zl[-1] - zl[0]).total_seconds() / 60)
    if len(zl) > 1:
        ort_aralik.append((zl[-1] - zl[0]).total_seconds() / (len(zl) - 1))

print(f"Başarısız deneme yapan farklı IP: {len(sayi)}")
print(f"Tek denemeden sonra kaybolan IP oranı: {sum(1 for s in sayi if s == 1) / len(sayi):.2f}")
print(f"Birden fazla hesap deneyen IP oranı: {sum(1 for h in hesap if h > 1) / len(hesap):.2f}\n")
print(f"{'Ölçüt':36s}{'%25':>10s}{'%50':>10s}{'%75':>10s}{'%90':>10s}{'%99':>10s}")
for ad, veri in [("IP başına başarısız deneme sayısı", sayi),
                 ("IP'nin aktif kaldığı süre (dakika)", sure_dk),
                 ("Denemeler arası ort. süre (saniye)", ort_aralik),
                 ("IP başına denenen hesap sayısı", hesap)]:
    print(f"{ad:36s}" + "".join(f"{yuzdelik(veri, p):10.1f}" for p in (25, 50, 75, 90, 99)))
