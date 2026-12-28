"""Proje 13 - Adım 6: 5, 15 ve 60 dakikalık pencerelerin hepsini çalıştırıp sonuçları sonuclar.txt dosyasında toplar.
Önce veri_uret.py çalışmış olmalı (veri.csv gerekir).
Kullanım: python sonuclari_topla.py
"""
import os, subprocess, sys

env = dict(os.environ, PYTHONIOENCODING="utf-8")

def calistir(*args):
    sonuc = subprocess.run([sys.executable, *args], capture_output=True, env=env)
    return (sonuc.stdout.decode("utf-8", errors="replace") + sonuc.stderr.decode("utf-8", errors="replace")).replace("\r", "")

with open("sonuclar.txt", "w", encoding="utf-8") as cikti:
    for pencere in (5, 15, 60):
        print(f"{pencere} dakikalık pencere çalışıyor...")
        cikti.write(f"\n{'#' * 70}\n# PENCERE: {pencere} DAKİKA\n{'#' * 70}\n")
        cikti.write(calistir("ozellik_cikar.py", str(pencere)))
        cikti.write(calistir("bol_ve_esik.py"))
        cikti.write(calistir("rastgele_orman.py", str(pencere)))
print("Bitti. Sonuçlar sonuclar.txt dosyasında.")
