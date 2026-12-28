"""Proje 13 - Gerçek log için ön işleme: ayrıştırma, sıralama, tekrar ayıklama ve anonimleştirme.
Girdi : OpenSSH logu (örn. SSH.log)
Çıktı : temiz_log.csv (zaman, kaynak, hesap, sonuc). Gerçek kayda saldırı etiketi VERİLMEZ.
Kullanım: python on_isleme.py SSH.log
"""
import csv, re, sys
from datetime import datetime
from collections import Counter

SATIR = re.compile(r'^(\w{3}\s+\d+\s[\d:]{8})\s\S+\ssshd\[(\d+)\]:\s(.*)$')
OLAY = re.compile(r'(Failed|Accepted) \S+ for (?:invalid user )?(.*?) from (\d+\.\d+\.\d+\.\d+)(?: port (\d+))?')
TEKRAR = re.compile(r'^message repeated (\d+) times')

sayac, olaylar, gorulen = Counter(), [], set()
yil, onceki_ay = 2017, 0          # logda yıl yok; Aralık -> Ocak geçişinde yıl 1 artırılır
with open(sys.argv[1], encoding="utf-8", errors="ignore") as f:
    for satir in f:
        sayac["satır"] += 1
        m = SATIR.match(satir.strip())
        if not m:
            sayac["ayrıştırılamayan"] += 1
            continue
        z, pid, mesaj = m.groups()
        o = OLAY.search(mesaj)
        if not o:
            sayac["giriş sonucu olmayan"] += 1
            continue
        t = datetime.strptime("2000 " + " ".join(z.split()), "%Y %b %d %H:%M:%S")
        if t.month < onceki_ay:
            yil += 1
        onceki_ay = t.month
        t = t.replace(year=yil)
        durum, hesap, ip, port = o.groups()
        if not hesap.strip():
            sayac["hesap adı boş"] += 1
            hesap = "(bos)"
        tekrar = TEKRAR.match(mesaj)
        # Aynı saniyedeki farklı girişler korunur: yalnızca bütün alanları (süreç no ve port dahil) aynı olan satır tekrardır
        anahtar = (t, pid, mesaj)
        if anahtar in gorulen:
            sayac["yinelenen (aynı saniye, süreç ve mesaj)"] += 1
        gorulen.add(anahtar)
        adet = int(tekrar.group(1)) if tekrar else 1    # "message repeated N times" satırı N ayrı denemedir
        if tekrar:
            sayac["'message repeated' ile gelen ek deneme"] += adet - 1
        olaylar += [(t, ip, hesap, "basarisiz" if durum == "Failed" else "basarili")] * adet

olaylar.sort(key=lambda o: o[0])
kaynak, hesaplar = {}, {}         # tutarlı takma kimlikler: aynı IP her zaman aynı K numarasını alır
with open("temiz_log.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["zaman", "kaynak", "hesap", "sonuc"])
    for t, ip, h, s in olaylar:
        k = kaynak.setdefault(ip, f"K{len(kaynak) + 1:04d}")
        a = hesaplar.setdefault(h, f"H{len(hesaplar) + 1:04d}")
        w.writerow([t.strftime("%Y-%m-%d %H:%M:%S"), k, a, s])

for ad, n in sayac.items():
    print(f"{ad:45s}{n:>9d}")
print(f"{'temiz olay':45s}{len(olaylar):>9d}   {dict(Counter(o[3] for o in olaylar))}")
print(f"{'farklı kaynak / hesap':45s}{len(kaynak):>9d} / {len(hesaplar)}")
