"""Proje 13 - Sentetik veriyle eğitilmiş modeli, kontrollü SSH laboratuvarının gerçek logunda test eder.
Model ve eşik ayarları deney_5dk.json dosyasından aynen alınır; laboratuvar verisiyle HİÇBİR ayar yapılmaz.
Girdi : lab_auth.log, lab_etiket.csv, deney_5dk.json, veri.csv + ozellik_cikar.py + bol_ve_esik.py (aynı klasörde)
Çıktı : lab_ozellikler.csv, lab_sonuc.json
Kullanım: python lab_test.py
"""
import csv, json, re, subprocess, sys
from collections import Counter
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
from ozellik_cikar import ozellik_tablosu, yaz

DK = 5
subprocess.run([sys.executable, "ozellik_cikar.py", str(DK)], check=True, capture_output=True)
subprocess.run([sys.executable, "bol_ve_esik.py"], check=True, capture_output=True)
with open(f"deney_{DK}dk.json", encoding="utf-8") as f:
    D = json.load(f)
def oku(ad):
    with open(ad, encoding="utf-8") as f:
        return list(csv.DictReader(f))

etiket = {(r["ip"], r["port"]): (r["senaryo"], int(r["etiket"])) for r in oku("lab_etiket.csv")}
S = re.compile(r"^(\w{3}\s+\d+\s[\d:]{8})\s\S+\ssshd\[\d+\]:\s(Failed|Accepted) password for (?:invalid user )?(\S+) from (\S+) port (\d+)")
olaylar, eslesmeyen = [], 0
with open("lab_auth.log", encoding="utf-8") as f:
    for satir in f:
        m = S.match(satir)
        if not m: continue
        z, durum, k, ip, port = m.groups()
        if (ip, port) not in etiket:
            eslesmeyen += 1; continue
        t = datetime.strptime("2026 " + " ".join(z.split()), "%Y %b %d %H:%M:%S")
        sen, e = etiket[(ip, port)]
        olaylar.append((t, ip, k, "basarisiz" if durum == "Failed" else "basarili", sen, e))

satirlar = ozellik_tablosu(olaylar, DK)      # sentetik veriyle aynı özellik fonksiyonu
yaz("lab_ozellikler.csv", satirlar)

def model(anahtar):
    ayar, oz = D["ayarlar"][anahtar], D["model_ozellikleri"][anahtar]
    m = RandomForestClassifier(n_estimators=ayar["agac_sayisi"], max_depth=ayar["derinlik"], min_samples_leaf=ayar["yaprak_min_ornek"],
                               max_features=ayar["bolunme_ozellik_sayisi"], class_weight="balanced", random_state=42)
    e = oku("egitim.csv")
    m.fit([[float(s[o]) for o in oz] for s in e], [int(s["etiket"]) for s in e])
    return [int(t) for t in m.predict([[float(s[o]) for o in oz] for s in satirlar])]

def olc(g, t):
    dp, yp, yn, dn = (sum(1 for a, b in zip(g, t) if (a, b) == c) for c in ((1, 1), (0, 1), (1, 0), (0, 0)))
    kes, duy = dp / (dp + yp) if dp + yp else 0, dp / (dp + yn) if dp + yn else 0
    return dict(dp=dp, yp=yp, yn=yn, dn=dn, dogruluk=(dp + dn) / len(g), kesinlik=kes, duyarlilik=duy,
                f1=2 * kes * duy / (kes + duy) if kes + duy else 0, yanlis_alarm=yp / (yp + dn) if yp + dn else 0)

tahmin = {f"Sabit eşik ({D['esik_b']}+)": [int(s["basarisiz_sayi"] >= D["esik_b"]) for s in satirlar],
          "Rastgele Orman": model("rf"), "Rastgele Orman (ilk sürüm, 6 özellik)": model("rf_temel")}
g = [s["etiket"] for s in satirlar]
print(f"giriş {len(olaylar)}  eşleşmeyen {eslesmeyen}  pencere {len(g)}  şüpheli {sum(g)}  normal {len(g) - sum(g)}")
print("senaryo/etiket:", dict(Counter((s["senaryo"], s["etiket"]) for s in satirlar)))
sonuc = {}
for ad, t in tahmin.items():
    m = olc(g, t); sonuc[ad] = dict(genel=m)
    print(f"\n{ad}: " + "  ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in m.items()))
    for sen in ("yogun", "yayilmis", "cok_hesap", "karma", "normal"):
        i = [j for j, s in enumerate(satirlar) if s["senaryo"] == sen]
        k = olc([g[j] for j in i], [t[j] for j in i]); sonuc[ad][sen] = k
        print(f"   {sen:10s} pencere {len(i):4d}  duyarlılık {k['duyarlilik']:.2f}  yanlış alarm {k['yanlis_alarm']:.2f} ({k['yp']})")
rf = tahmin["Rastgele Orman"]
for ad, c in (("Yanlış alarmlar", (0, 1)), ("Kaçırılanlar", (1, 0))):
    h = [s for s, a, b in zip(satirlar, g, rf) if (a, b) == c]
    print("\n" + ad, Counter((s["senaryo"], s["basarisiz_sayi"], s["basarisizlik_orani"]) for s in h).most_common(8))
with open("lab_sonuc.json", "w", encoding="utf-8") as f:
    json.dump(sonuc, f, ensure_ascii=False, indent=2)
