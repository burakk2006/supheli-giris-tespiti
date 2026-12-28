"""Proje 13 - Sonuç grafiklerini çizer.
Girdi : deney_5dk.json, deney_15dk.json, deney_60dk.json (sonuclari_topla.py çıktıları)
Çıktı : grafik_f1.png, grafik_senaryo.png, grafik_matris.png, grafik_onem.png
Kurulum (bir kez): pip install matplotlib
Kullanım: python grafikler.py
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PENCERELER = [5, 15, 60]
MAVI, TURUNCU, YAZI, SOLUK, IZGARA = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e1e0d9"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": YAZI, "axes.edgecolor": IZGARA,
                     "axes.labelcolor": SOLUK, "xtick.color": SOLUK, "ytick.color": SOLUK, "savefig.dpi": 200})
D = {}
for p in PENCERELER:
    with open(f"deney_{p}dk.json", encoding="utf-8") as f:
        D[p] = json.load(f)

def tr(x):
    return f"{x:.2f}".replace(".", ",")

def ikili(ax, etiketler, esik, rf):
    for i, (e, r) in enumerate(zip(esik, rf)):
        for x, v, renk in [(i - 0.17, e, TURUNCU), (i + 0.17, r, MAVI)]:
            ax.bar(x, v, 0.31, color=renk)
            ax.text(x, v + 0.02, tr(v), ha="center", fontsize=10)
    ax.set_xticks(range(len(etiketler)), etiketler)
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "0,25", "0,50", "0,75", "1"])
    ax.grid(axis="y", color=IZGARA, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)

def lejant(fig):
    kutu = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (TURUNCU, MAVI)]
    fig.legend(kutu, ["Sabit eşik (yanlış alarm ≤ %5)", "Rastgele Orman"], loc="upper left", bbox_to_anchor=(0.06, 0.91), ncol=2, frameon=False)

def baslik(fig, metin):
    fig.suptitle(metin, x=0.07, y=0.975, ha="left", fontsize=13, fontweight="bold")

# 1) F1, pencerelere göre
fig, ax = plt.subplots(figsize=(8, 4.5))
ikili(ax, [f"{p} dakika" for p in PENCERELER], [D[p]["genel"]["esik_b"]["f1"] for p in PENCERELER], [D[p]["genel"]["rf"]["f1"] for p in PENCERELER])
ax.set_ylabel("F1 (test kümesi)")
baslik(fig, "Pencere uzunluğuna göre F1"); lejant(fig)
fig.subplots_adjust(left=0.1, right=0.97, top=0.82, bottom=0.09); fig.savefig("grafik_f1.png"); plt.close(fig)

# 2) Senaryolara göre duyarlılık (15 dakika)
sen = [("yogun", "Yoğun"), ("yayilmis", "Zamana yayılmış"), ("cok_hesap", "Çok hesaba dağılım"), ("karma", "Karma")]
s = D[15]["senaryo"]
fig, ax = plt.subplots(figsize=(8, 4.5))
ikili(ax, [a for _, a in sen], [s["esik_b"][k]["duyarlilik"] for k, _ in sen], [s["rf"][k]["duyarlilik"] for k, _ in sen])
ax.set_ylabel("Duyarlılık (test kümesi)")
baslik(fig, "Senaryolara göre duyarlılık, 15 dakikalık pencere"); lejant(fig)
fig.subplots_adjust(left=0.1, right=0.97, top=0.82, bottom=0.09); fig.savefig("grafik_senaryo.png"); plt.close(fig)

# 3) Karmaşıklık matrisleri (15 dakika)
fig, eksenler = plt.subplots(1, 2, figsize=(8, 4.1))
for ax, k, ad in zip(eksenler, ["esik_b", "rf"], [f"Sabit eşik ({D[15]['esik_b']}+)", "Rastgele Orman"]):
    m = D[15]["genel"][k]
    for (x, yy), v, not_, dogru in [((0, 1), m["dn"], "DN", 1), ((1, 1), m["yp"], "YP (yanlış alarm)", 0), ((0, 0), m["yn"], "YN (kaçırılan)", 0), ((1, 0), m["dp"], "DP", 1)]:
        ax.add_patch(plt.Rectangle((x + .02, yy + .02), .96, .96, color="#cde2fb" if dogru else "#f0efec"))
        ax.text(x + .5, yy + .55, str(v), ha="center", va="center", fontsize=20, fontweight="bold")
        ax.text(x + .5, yy + .24, not_, ha="center", va="center", fontsize=9, color=SOLUK)
    ax.set(xlim=(0, 2), ylim=(0, 2), title=ad, xlabel="Tahmin")
    ax.set_xticks([.5, 1.5], ["Normal", "Şüpheli"]); ax.set_yticks([.5, 1.5], ["Şüpheli", "Normal"], rotation=90, va="center")
    ax.spines[:].set_visible(False); ax.tick_params(length=0)
eksenler[0].set_ylabel("Gerçek")
baslik(fig, "Karmaşıklık matrisi, 15 dakikalık pencere (test kümesi)")
fig.subplots_adjust(left=0.1, right=0.97, top=0.81, bottom=0.14, wspace=0.22); fig.savefig("grafik_matris.png"); plt.close(fig)

# 4) Özellik önemi (15 dakika)
ADLAR = {"basarisiz_sayi": "Başarısız giriş sayısı", "yogunluk": "Giriş yoğunluğu", "hesap_cesitliligi": "Hesap çeşitliliği",
         "ort_aralik": "Ortalama aralık", "min_aralik": "En kısa aralık", "basarisizlik_orani": "Başarısızlık oranı",
         "gecmis_basarisiz": "Geçmiş: başarısız giriş", "gecmis_hatali_pencere": "Geçmiş: yalnız hatalı pencere", "gecmis_basarili": "Geçmiş: başarılı giriş",
         "hesap_basarisizlik_orani": "Hesap başarısızlık oranı", "hesap_hata_serisi": "Hesapta art arda hata"}
onem = sorted(D[15]["ozellik_onemi"].items(), key=lambda x: x[1])
fig, ax = plt.subplots(figsize=(8, 5.2))
for i, (k, v) in enumerate(onem):
    ax.barh(i, max(v, 0), 0.5, color=MAVI)
    ax.text(max(v, 0) + 0.001, i, f"{v:.3f}".replace(".", ","), va="center", fontsize=10)
ax.set_yticks(range(len(onem)), [ADLAR[k] for k, _ in onem])
ax.set_xticks([]); ax.set_xlim(0, max(v for _, v in onem) * 1.15)
ax.set_xlabel("Özellik karıştırıldığında F1'deki düşüş (doğrulama kümesi)")
ax.spines[["top", "right", "bottom"]].set_visible(False); ax.tick_params(length=0)
baslik(fig, "Özellik önemi, 15 dakikalık pencere")
fig.subplots_adjust(left=0.34, right=0.97, top=0.9, bottom=0.12); fig.savefig("grafik_onem.png")
print("4 grafik yazıldı.")
