"""Proje 13 - OpenSSH logunu ayrıştırır ve ilk sayımları çıkarır.
Kullanım: python log_analiz.py OpenSSH_2k.log
"""
import re, sys
from collections import Counter

LINE = re.compile(r'^(\w{3}\s+\d+\s[\d:]{8})\s\S+\ssshd\[(\d+)\]:\s(.*)$')
FAILED = re.compile(r'Failed password for (?:invalid user\s+)?(\S+) from (\d+\.\d+\.\d+\.\d+)')
TEKRAR = re.compile(r'^message repeated (\d+) times')   # sshd aynı mesajı N kez yazmak yerine tek satırda toplar
INVALID = re.compile(r'Invalid user\s+(\S+) from (\d+\.\d+\.\d+\.\d+)')

def parse(path):
    kayitlar = []
    with open(path, encoding='utf-8', errors='ignore') as f:
        for satir in f:
            m = LINE.match(satir.strip())
            if not m:
                continue
            zaman, pid, mesaj = m.groups()
            if (r := FAILED.search(mesaj)):
                tekrar = TEKRAR.match(mesaj)
                adet = int(tekrar.group(1)) if tekrar else 1
                kayitlar += [(zaman, r.group(1), r.group(2), 'failed_password')] * adet
            elif (r := INVALID.search(mesaj)):
                kayitlar.append((zaman, r.group(1), r.group(2), 'invalid_user'))
    return kayitlar

if __name__ == '__main__':
    veri = parse(sys.argv[1])
    sonuc = Counter(k[3] for k in veri)
    print('Toplam satır:', sum(1 for _ in open(sys.argv[1], errors='ignore')))
    print('Sonuç sayıları:', dict(sonuc))
    f = [k for k in veri if k[3] == 'failed_password']
    print('\nEn çok başarısız deneme alan kullanıcılar:')
    for u, n in Counter(k[1] for k in f).most_common(5): print(f'  {u}: {n}')
    print('\nEn çok başarısız deneme yapan IP adresleri:')
    for ip, n in Counter(k[2] for k in f).most_common(5): print(f'  {ip}: {n}')
