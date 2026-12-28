"""Proje 13 - Deneyi 10 farklı rastgele veriyle tekrarlar; sonuçların şansa bağlı olup olmadığını gösterir.
Her denemede veri baştan üretilir, IP'ler yeniden bölünür, eşik ve model ayarları yeniden seçilir.
Çıktı : coklu_deneme.csv ve ekranda ortalama, standart sapma, en düşük, en yüksek
Kullanım: python coklu_deneme.py     (uzun sürer)
"""
import csv, json, os, shutil, statistics, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

TOHUMLAR = range(1, 11)
YONTEMLER = ("esik_b", "rf", "rf_temel", "rf_oransiz", "rf_iki_oransiz")
BURASI = os.path.dirname(os.path.abspath(__file__))
KODLAR = ["veri_uret.py", "ozellik_cikar.py", "bol_ve_esik.py", "rastgele_orman.py"]

def dene(tohum):
    sonuc = []
    with tempfile.TemporaryDirectory() as k:
        for kod in KODLAR:
            shutil.copy(os.path.join(BURASI, kod), k)
        def calistir(*a):
            subprocess.run([sys.executable, *map(str, a)], cwd=k, check=True, capture_output=True,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        calistir("veri_uret.py", tohum)
        for p in (5, 15, 60):
            calistir("ozellik_cikar.py", p)
            calistir("bol_ve_esik.py")
            calistir("rastgele_orman.py", p)
            with open(os.path.join(k, f"deney_{p}dk.json"), encoding="utf-8") as f:
                d = json.load(f)
            for y in YONTEMLER:
                g, s = d["genel"][y], d["senaryo"][y]
                sonuc.append(dict(tohum=tohum, pencere=p, yontem=y, f1=g["f1"], kesinlik=g["kesinlik"], duyarlilik=g["duyarlilik"], yanlis_alarm=g["yao"],
                                  **{f"duy_{x}": s[x]["duyarlilik"] for x in ("yogun", "yayilmis", "cok_hesap", "karma")}))
    print(f"tohum {tohum} bitti", flush=True)
    return sonuc

if __name__ == "__main__":
    with ThreadPoolExecutor(2) as havuz:
        satirlar = [s for r in havuz.map(dene, TOHUMLAR) for s in r]
    with open("coklu_deneme.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    for olcut in ("f1", "yanlis_alarm", "duy_yogun", "duy_yayilmis", "duy_cok_hesap", "duy_karma"):
        print(f"\n{olcut}  (ortalama ± std, en düşük - en yüksek)")
        for p in (5, 15, 60):
            for y in YONTEMLER:
                v = [s[olcut] for s in satirlar if s["pencere"] == p and s["yontem"] == y]
                print(f"  {p:2d} dk {y:15s} {statistics.mean(v):.3f} ± {statistics.stdev(v):.3f}  ({min(v):.3f} - {max(v):.3f})")
