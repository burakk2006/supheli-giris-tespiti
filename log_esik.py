"""Proje 13 - Temel yöntem: eşik kuralı.
Kural: Bir IP, PENCERE_DK dakika içinde ESIK veya daha fazla başarısız giriş yaparsa şüpheli.
Kullanım: python log_esik.py OpenSSH_2k.log.txt
"""
import sys
from datetime import datetime, timedelta
from collections import defaultdict
from log_analiz import parse   # önceki scriptteki ayrıştırıcıyı kullanır

ESIK = 5          # bu sayıda veya daha fazla başarısız deneme
PENCERE_DK = 10   # bu kadar dakika içinde

def zaman_cevir(z):
    # Logda yıl yok, sabit bir yıl ekliyoruz (sadece süre farkı hesaplamak için)
    return datetime.strptime('2000 ' + ' '.join(z.split()), '%Y %b %d %H:%M:%S')

def supheli_ipler(kayitlar):
    ip_zamanlari = defaultdict(list)
    for zaman, kullanici, ip, sonuc in kayitlar:
        if sonuc == 'failed_password':
            ip_zamanlari[ip].append(zaman_cevir(zaman))
    sonuc = []
    pencere = timedelta(minutes=PENCERE_DK)
    for ip, zamanlar in ip_zamanlari.items():
        zamanlar.sort()
        en_fazla, ilk = 0, None
        j = 0
        for i in range(len(zamanlar)):
            while zamanlar[i] - zamanlar[j] > pencere:
                j += 1
            adet = i - j + 1
            if adet > en_fazla:
                en_fazla, ilk = adet, zamanlar[j]
        if en_fazla >= ESIK:
            sonuc.append((ip, len(zamanlar), en_fazla, ilk))
    return sorted(sonuc, key=lambda x: -x[1])

if __name__ == '__main__':
    kayitlar = parse(sys.argv[1])
    ipler = {k[2] for k in kayitlar if k[3] == 'failed_password'}
    sup = supheli_ipler(kayitlar)
    print(f'Kural: {PENCERE_DK} dakikada {ESIK}+ başarısız giriş')
    print(f'Toplam IP: {len(ipler)}   Şüpheli IP: {len(sup)}\n')
    print(f'{"IP":<18}{"Toplam":>8}{"Pencerede":>11}  İlk zaman')
    for ip, toplam, pencere_adet, ilk in sup:
        print(f'{ip:<18}{toplam:>8}{pencere_adet:>11}  {ilk.strftime("%b %d %H:%M:%S")}')
