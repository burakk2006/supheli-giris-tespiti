"""Proje 13 - Adım 4: Rastgele Orman modelini eğitir ve sabit eşikli yöntemle test kümesinde karşılaştırır.
Girdi : egitim.csv, dogrulama.csv, test.csv  (bol_ve_esik.py çıktıları)
Kurulum (bir kez): pip install scikit-learn
Kullanım: python rastgele_orman.py [pencere_dakika]   (dakika verilirse deney_<dakika>dk.json kaydı da yazılır)
"""
import csv, itertools, json, platform, sys
from collections import Counter
import numpy, sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance

from ozellik_cikar import OZELLIKLER, PENCERE_OZ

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
    en_iyi, en_iyi_f1, ayar = None, -1, None
    for n, d, l, mf in itertools.product([50, 100, 200], [3, 5, None], [1, 3], [1, "sqrt", None]):
        m = RandomForestClassifier(n_estimators=n, max_depth=d, min_samples_leaf=l, max_features=mf,
                                   class_weight="balanced", random_state=42)
        m.fit(X(egitim, ozellikler), y(egitim))
        f1 = olc(y(dogrulama), list(m.predict(X(dogrulama, ozellikler))))["f1"]
        if f1 > en_iyi_f1:
            en_iyi, en_iyi_f1 = m, f1
            ayar = dict(agac_sayisi=n, derinlik=d, yaprak_min_ornek=l, bolunme_ozellik_sayisi=mf)
    return en_iyi, ayar

# Karşılaştırma modelleri: 6 özellikli ilk sürüm ve oran özellikleri çıkarılmış sürümler
ORANSIZ = [o for o in OZELLIKLER if o != "basarisizlik_orani"]
IKI_ORANSIZ = [o for o in ORANSIZ if o != "hesap_basarisizlik_orani"]
MODELLER = {"rf": ("Rastgele Orman (11 özellik)", OZELLIKLER), "rf_temel": ("Rastgele Orman (ilk sürüm, 6 özellik)", PENCERE_OZ),
            "rf_oransiz": ("RO, IP başarısızlık oranı olmadan", ORANSIZ), "rf_iki_oransiz": ("RO, iki oran özelliği de olmadan", IKI_ORANSIZ)}
egitilen = {k: rf_egit(oz) for k, (_, oz) in MODELLER.items()}
rf, ayar = egitilen["rf"]
for k, (ad, _) in MODELLER.items():
    print(f"Seçilen ayar, {ad}: {egitilen[k][1]}")

gercek = y(test)
e_a, e_b = esik_sec(), esik_sec(0.05)
yontemler = {
    f"Sabit eşik (a) F1 en yüksek, {e_a}+": esik_tahmin(test, e_a),
    f"Sabit eşik (b) yanlış alarm<=%5, {e_b}+": esik_tahmin(test, e_b),
}
for k, (ad, oz) in MODELLER.items():
    yontemler[ad] = [int(t) for t in egitilen[k][0].predict(X(test, oz))]
KISA = ["esik_a", "esik_b", *MODELLER]

print("\nTEST KÜMESİ KARŞILAŞTIRMASI")
print(f"{'Yöntem':46s}{'DP':>5s}{'YP':>5s}{'YN':>5s}{'DN':>6s}{'Doğruluk':>9s}{'Kesinlik':>9s}{'Duyarlılık':>11s}{'F1':>6s}{'Yanlış alarm':>13s}")
genel = {}
for kisa, (ad, tahmin) in zip(KISA, yontemler.items()):
    m = genel[kisa] = olc(gercek, tahmin)
    print(f"{ad:46s}{m['dp']:5d}{m['yp']:5d}{m['yn']:5d}{m['dn']:6d}{m['dogruluk']:9.2f}{m['kesinlik']:9.2f}{m['duyarlilik']:11.2f}{m['f1']:6.2f}{m['yao']:13.3f}")

print("\nSENARYO BAZINDA (saldırı pencerelerinde duyarlılık, normal pencerelerde yanlış alarm oranı)")
senaryolar = ["yogun", "yayilmis", "cok_hesap", "karma", "normal"]
print(f"{'Yöntem':46s}{'yogun':>10s}{'yayilmis':>10s}{'cok_hesap':>10s}{'karma duy.':>12s}{'karma YA':>10s}{'karma F1':>10s}{'normal YA':>11s}")
senaryo_sonuc = {}
for kisa, (ad, tahmin) in zip(KISA, yontemler.items()):
    r = {}
    for sen in senaryolar:
        idx = [i for i, s in enumerate(test) if s["senaryo"] == sen]
        r[sen] = olc([gercek[i] for i in idx], [tahmin[i] for i in idx])
    senaryo_sonuc[kisa] = r
    print(f"{ad:46s}{r['yogun']['duyarlilik']:10.2f}{r['yayilmis']['duyarlilik']:10.2f}{r['cok_hesap']['duyarlilik']:10.2f}"
          f"{r['karma']['duyarlilik']:12.2f}{r['karma']['yao']:10.2f}{r['karma']['f1']:10.2f}{r['normal']['yao']:11.3f}")

print("\nDUYARLILIK FARKI (Rastgele Orman - sabit eşik (b))")
for sen in ["yogun", "yayilmis", "cok_hesap", "karma"]:
    print(f"  {sen:10s} {senaryo_sonuc['rf'][sen]['duyarlilik'] - senaryo_sonuc['esik_b'][sen]['duyarlilik']:+.2f}")

print("\nHATA ANALİZİ (Rastgele Orman)")
rf_t = yontemler[MODELLER["rf"][0]]
for ad, g, t in [("Yanlış alarm veren normal pencereler", 0, 1), ("Kaçırılan saldırı pencereleri", 1, 0)]:
    hatali = [s for i, s in enumerate(test) if gercek[i] == g and rf_t[i] == t]
    print(f"  {ad}: {len(hatali)}  senaryolar: {dict(Counter(s['senaryo'] for s in hatali))}")
    for s in hatali[:3]:
        print("     ", {o: s[o] for o in OZELLIKLER})

print("\nÖZELLİK ÖNEMİ (doğrulama kümesinde, permütasyon yöntemi)")
sonuc = permutation_importance(rf, X(dogrulama, OZELLIKLER), y(dogrulama), n_repeats=10, random_state=42, scoring="f1")
onem = {ad: float(d) for ad, d in sorted(zip(OZELLIKLER, sonuc.importances_mean), key=lambda x: -x[1])}
for ad, deger in onem.items():
    print(f"  {ad:26s} {deger:.3f}")

# ---- Deney kaydı (tekrarlanabilirlik için) ----
def dagilim(liste):
    p = sum(y(liste))
    return dict(pencere=len(liste), supheli=p, normal=len(liste) - p, supheli_yuzde=round(100 * p / len(liste), 1))

if len(sys.argv) > 1:
    kayit = dict(pencere_dk=int(sys.argv[1]), tohum=42, ozellikler=OZELLIKLER,
                 surumler=dict(python=platform.python_version(), scikit_learn=sklearn.__version__, numpy=numpy.__version__),
                 bolme=dict(egitim=dagilim(egitim), dogrulama=dagilim(dogrulama), test=dagilim(test)),
                 esik_a=e_a, esik_b=e_b, ayarlar={k: v[1] for k, v in egitilen.items()}, model_ozellikleri={k: v[1] for k, v in MODELLER.items()},
                 genel=genel, senaryo=senaryo_sonuc, ozellik_onemi=onem)
    with open(f"deney_{sys.argv[1]}dk.json", "w", encoding="utf-8") as f:
        json.dump(kayit, f, ensure_ascii=False, indent=2)
