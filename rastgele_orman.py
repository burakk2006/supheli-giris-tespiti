"""Proje 13 - Adım 4: Rastgele Orman modelini eğitir ve sabit eşikli yöntemle test kümesinde karşılaştırır.
Girdi : egitim.csv, dogrulama.csv, test.csv  (bol_ve_esik.py çıktıları)
Kurulum (bir kez): pip install scikit-learn
Kullanım: python rastgele_orman.py
"""
import csv, itertools
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance

OZELLIKLER = ["basarisiz_sayi", "yogunluk", "hesap_cesitliligi", "ort_aralik", "min_aralik", "basarisizlik_orani"]

def oku(ad):
    with open(ad + ".csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))

egitim, dogrulama, test = oku("egitim"), oku("dogrulama"), oku("test")

def X(satirlar, ozellikler):
    return [[float(s[o]) for o in ozellikler] for s in satirlar]
def y(satirlar):
    return [int(s["etiket"]) for s in satirlar]

def olc(gercek, tahmin):
    dp = sum(1 for g, t in zip(gercek, tahmin) if g == 1 and t == 1)
    yp = sum(1 for g, t in zip(gercek, tahmin) if g == 0 and t == 1)
    yn = sum(1 for g, t in zip(gercek, tahmin) if g == 1 and t == 0)
    dn = sum(1 for g, t in zip(gercek, tahmin) if g == 0 and t == 0)
    kes = dp / (dp + yp) if dp + yp else 0.0
    duy = dp / (dp + yn) if dp + yn else 0.0
    f1 = 2 * kes * duy / (kes + duy) if kes + duy else 0.0
    yao = yp / (yp + dn) if yp + dn else 0.0
    dogruluk = (dp + dn) / len(gercek)
    return dict(dp=dp, yp=yp, yn=yn, dn=dn, dogruluk=dogruluk, kesinlik=kes, duyarlilik=duy, f1=f1, yao=yao)

# ---- Temel yöntem: sabit eşik (eşik doğrulama kümesinde seçilir) ----
def esik_sec(ya_siniri=None):
    gercek = y(dogrulama)
    adaylar = {}
    for e in range(1, 61):
        t = [1 if int(s["basarisiz_sayi"]) >= e else 0 for s in dogrulama]
        adaylar[e] = olc(gercek, t)
    uygun = [e for e in adaylar if ya_siniri is None or adaylar[e]["yao"] <= ya_siniri]
    return max(uygun, key=lambda e: (adaylar[e]["f1"], -e))

def esik_tahmin(liste, e):
    return [1 if int(s["basarisiz_sayi"]) >= e else 0 for s in liste]

# ---- Rastgele Orman: hiperparametreler yalnızca doğrulama kümesiyle seçilir ----
def rf_egit(ozellikler):
    en_iyi, en_iyi_f1 = None, -1
    for n, d, l in itertools.product([50, 100, 200], [3, 5, None], [1, 3]):
        m = RandomForestClassifier(n_estimators=n, max_depth=d, min_samples_leaf=l,
                                   class_weight="balanced", random_state=42)
        m.fit(X(egitim, ozellikler), y(egitim))
        f1 = olc(y(dogrulama), list(m.predict(X(dogrulama, ozellikler))))["f1"]
        if f1 > en_iyi_f1:
            en_iyi, en_iyi_f1, ayar = m, f1, (n, d, l)
    return en_iyi, ayar

rf, ayar = rf_egit(OZELLIKLER)
rf2, ayar2 = rf_egit([o for o in OZELLIKLER if o != "basarisizlik_orani"])
print(f"Seçilen RF ayarı (ağaç sayısı, derinlik, yaprak min. örnek): {ayar}")

gercek = y(test)
e_a, e_b = esik_sec(), esik_sec(0.05)
yontemler = {
    f"Sabit eşik (a) F1 en yüksek, {e_a}+": esik_tahmin(test, e_a),
    f"Sabit eşik (b) yanlış alarm<=%5, {e_b}+": esik_tahmin(test, e_b),
    "Rastgele Orman": list(rf.predict(X(test, OZELLIKLER))),
    "Rastgele Orman (başarısızlık oranı olmadan)": list(rf2.predict(X(test, [o for o in OZELLIKLER if o != "basarisizlik_orani"]))),
}

print("\nTEST KÜMESİ KARŞILAŞTIRMASI")
print(f"{'Yöntem':46s}{'Doğruluk':>9s}{'Kesinlik':>9s}{'Duyarlılık':>11s}{'F1':>6s}{'Yanlış alarm':>13s}")
for ad, tahmin in yontemler.items():
    m = olc(gercek, tahmin)
    print(f"{ad:46s}{m['dogruluk']:9.2f}{m['kesinlik']:9.2f}{m['duyarlilik']:11.2f}{m['f1']:6.2f}{m['yao']:13.2f}")

print("\nSENARYO BAZINDA (saldırı senaryolarında duyarlılık, normalde yanlış alarm oranı)")
senaryolar = ["yogun", "yayilmis", "cok_hesap", "normal"]
print(f"{'Yöntem':46s}" + "".join(f"{s:>11s}" for s in senaryolar))
for ad, tahmin in yontemler.items():
    satir = f"{ad:46s}"
    for sen in senaryolar:
        idx = [i for i, s in enumerate(test) if s["senaryo"] == sen]
        satir += f"{sum(tahmin[i] for i in idx) / len(idx):11.2f}"
    print(satir)

print("\nÖZELLİK ÖNEMİ (doğrulama kümesinde, permütasyon yöntemi)")
sonuc = permutation_importance(rf, X(dogrulama, OZELLIKLER), y(dogrulama), n_repeats=10, random_state=42, scoring="f1")
for ad, deger in sorted(zip(OZELLIKLER, sonuc.importances_mean), key=lambda x: -x[1]):
    print(f"  {ad:20s} {deger:.3f}")
