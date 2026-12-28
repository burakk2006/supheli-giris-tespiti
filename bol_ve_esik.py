"""Proje 13 - Adım 3: Veriyi eğitim/doğrulama/test olarak ayırır ve sabit eşikli temel yöntemi değerlendirir.
Girdi : ozellikler.csv  (ozellik_cikar.py çıktısı)
Çıktı : egitim.csv, dogrulama.csv, test.csv ve ekranda eşik yönteminin sonuçları
Kullanım: python bol_ve_esik.py
"""
import csv, random
from collections import defaultdict

rnd = random.Random(42)

with open("ozellikler.csv", encoding="utf-8") as f:
    satirlar = list(csv.DictReader(f))
for s in satirlar:
    s["etiket"] = int(s["etiket"])
    s["basarisiz_sayi"] = int(s["basarisiz_sayi"])

# 1) IP bazında bölme: bir IP'nin bütün pencereleri aynı kümeye girer (veri sızıntısını önler).
#    Her senaryo kendi içinde %60 / %20 / %20 ayrılır, böylece her kümede her senaryo bulunur.
ip_senaryo = {s["ip"]: s["senaryo"] for s in satirlar}
senaryo_ipleri = defaultdict(list)
for ip, sen in ip_senaryo.items():
    senaryo_ipleri[sen].append(ip)

kume_of = {}
for sen, ipler in senaryo_ipleri.items():
    ipler.sort()
    rnd.shuffle(ipler)
    n = len(ipler)
    a, b = int(n * 0.6), int(n * 0.8)
    for i, ip in enumerate(ipler):
        kume_of[ip] = "egitim" if i < a else ("dogrulama" if i < b else "test")

kumeler = {"egitim": [], "dogrulama": [], "test": []}
for s in satirlar:
    kumeler[kume_of[s["ip"]]].append(s)

alanlar = list(satirlar[0].keys())
for ad, liste in kumeler.items():
    with open(ad + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(liste)
    poz = sum(s["etiket"] for s in liste)
    print(f"{ad:10s} pencere: {len(liste):4d}  saldırı: {poz:4d}  normal: {len(liste) - poz:4d}  IP: {len({s['ip'] for s in liste})}")

# 2) Ölçüt fonksiyonları
def olc(gercek, tahmin):
    dp = sum(1 for g, t in zip(gercek, tahmin) if g == 1 and t == 1)
    yp = sum(1 for g, t in zip(gercek, tahmin) if g == 0 and t == 1)
    yn = sum(1 for g, t in zip(gercek, tahmin) if g == 1 and t == 0)
    dn = sum(1 for g, t in zip(gercek, tahmin) if g == 0 and t == 0)
    kes = dp / (dp + yp) if dp + yp else 0.0
    duy = dp / (dp + yn) if dp + yn else 0.0
    f1 = 2 * kes * duy / (kes + duy) if kes + duy else 0.0
    yao = yp / (yp + dn) if yp + dn else 0.0
    return dict(dp=dp, yp=yp, yn=yn, dn=dn, kesinlik=kes, duyarlilik=duy, f1=f1, yanlis_alarm=yao)

def tahmin_et(liste, esik):
    return [1 if s["basarisiz_sayi"] >= esik else 0 for s in liste]

# 3) Eşiği YALNIZCA doğrulama kümesinde seç (test kümesine bakılmaz). İki ölçüt deniyoruz:
#    (a) F1'i en yüksek yapan eşik
#    (b) yanlış alarm oranı %5'i geçmeyen eşikler arasında F1'i en yüksek olan (gerçekçi: güvenlik ekibi çok yanlış alarm istemez)
YA_SINIRI = 0.05
dog = kumeler["dogrulama"]
dog_gercek = [s["etiket"] for s in dog]
sonuclar = {e: olc(dog_gercek, tahmin_et(dog, e)) for e in range(1, 61)}
esik_a = max(sonuclar, key=lambda e: (sonuclar[e]["f1"], -e))
uygun = [e for e in sonuclar if sonuclar[e]["yanlis_alarm"] <= YA_SINIRI]
esik_b = max(uygun, key=lambda e: (sonuclar[e]["f1"], -e)) if uygun else max(sonuclar)
test = kumeler["test"]
gercek = [s["etiket"] for s in test]

def rapor(ad, esik):
    m = olc(gercek, tahmin_et(test, esik))
    print(f"\n=== {ad}: eşik = pencerede {esik}+ başarısız giriş ===")
    print(f"TEST  DP={m['dp']} YP={m['yp']} YN={m['yn']} DN={m['dn']}")
    print(f"      Kesinlik={m['kesinlik']:.2f}  Duyarlılık={m['duyarlilik']:.2f}  F1={m['f1']:.2f}  Yanlış alarm oranı={m['yanlis_alarm']:.2f}")
    for sen in ["yogun", "yayilmis", "cok_hesap", "karma", "normal"]:
        alt = [s for s in test if s["senaryo"] == sen]
        if not alt: continue
        if sen == "karma":      # hem normal hem saldırı penceresi içerir, bu yüzden bütün ölçütler verilir
            k = olc([s["etiket"] for s in alt], tahmin_et(alt, esik))
            print(f"      {sen:10s} pencere: {len(alt):3d}  duyarlılık {k['duyarlilik']:.2f}  yanlış alarm {k['yanlis_alarm']:.2f}  F1 {k['f1']:.2f}")
            continue
        t = tahmin_et(alt, esik)
        if sen == "normal":
            print(f"      {sen:10s} pencere: {len(alt):3d}  yanlış alarm: {sum(t)} (oran {sum(t)/len(alt):.2f})")
        else:
            print(f"      {sen:10s} pencere: {len(alt):3d}  yakalanan: {sum(t)} (duyarlılık {sum(t)/len(alt):.2f})")

rapor("(a) F1'i en yüksek eşik", esik_a)
rapor("(b) Yanlış alarm <= %5 koşullu eşik", esik_b)
