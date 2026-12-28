"""Proje 13 - Adım 1 (v3): Gerçek logdaki dağılımlara yaklaştırılmış, etiketli sentetik oturum açma verisi üretir.
Gerçek log (LogHub OpenSSH, 1007 IP) ilk ölçümleri: IP başına deneme medyan 4, %90'ı 67, %99'u 7135
("message repeated" satırları doğru sayılınca: 6, 70, 8755; üretim ayarları ilk ölçüme göredir);
aktif kalma süresi medyan ~12 sn, %90'ı ~7 gün; IP'lerin %32'si birden fazla hesap dener.
Senaryolar: normal, yogun (kısa patlamadan büyük seline), yayilmis (yavaş), cok_hesap,
karma (aynı kaynaktan hem normal kullanıcı hem saldırgan girişleri gelir).
Çıktı: veri.csv  (zaman, ip, kullanici, sonuc, senaryo, etiket)
Kullanım: python veri_uret.py [tohum]     (varsayılan 42)
"""
import csv, math, random, sys
from datetime import datetime, timedelta
from collections import Counter

TOHUM = int(sys.argv[1]) if len(sys.argv) > 1 else 42
rnd = random.Random(TOHUM)
BASLA = datetime(2026, 1, 5, 0, 0, 0)
SURE_SAAT = 72

N_BIREYSEL = 1500    # normal bireysel kullanıcı IP sayısı
N_OFIS = 60          # ortak çıkışlı ofis IP sayısı
N_KILITLI = 100       # şifresini unutup uzun süre hata yapan normal kullanıcılar (zor normal örnek)
N_YOGUN = 40         # kısa sürede çok deneme (3 ile 2000 arası, çoğu küçük)
N_YAYILMIS = 40      # saatlere yayılmış yavaş saldırı
N_COKHESAP = 30      # çok hesaba dağılım (parola püskürtme)
N_KARMA = 40         # normal ve şüpheli olayların birlikte görüldüğü ortak çıkışlı IP
P_BASARI = 0.25      # saldırganın bir hesabı ele geçirme (başarılı giriş) olasılığı

NORMAL_ADLAR = ["ayse", "mehmet", "ali", "zeynep", "can", "elif", "emre", "selin", "deniz", "burak"]
SALDIRI_ADLARI = ["root", "admin", "test", "oracle", "ubuntu", "user", "guest", "postgres", "git", "support"]
HESAPLAR = SALDIRI_ADLARI + [f"user{i}" for i in range(1, 60)]

olaylar = []   # (zaman, ip, kullanici, sonuc, senaryo, etiket)

def ip_uret():
    return ".".join(str(rnd.randint(11, 223)) if i == 0 else str(rnd.randint(1, 254)) for i in range(4))

def rastgele_an():
    return BASLA + timedelta(seconds=rnd.randint(0, SURE_SAAT * 3600 - 1))

def logu(a, b):                      # a ile b arasında logaritmik dağılımlı tamsayı (çoğu küçük, bazısı çok büyük)
    return int(math.exp(rnd.uniform(math.log(a), math.log(b))))

def sn(saniye):
    return timedelta(seconds=saniye)

def basari_ekle(ip, hesap, t, senaryo):   # bazı saldırganlar sonunda bir hesabı ele geçirir
    if rnd.random() < P_BASARI:
        olaylar.append((t + sn(rnd.randint(20, 300)), ip, hesap, "basarili", senaryo, 1))

# 1) Normal kullanıcılar
def normal_uret(ip, kullanicilar):
    for k in kullanicilar:
        for _ in range(rnd.randint(3, 8)):
            t = rastgele_an()
            hata, r = 0, rnd.random()
            if r < 0.04: hata = 5
            elif r < 0.25: hata = rnd.randint(1, 2)
            for _ in range(hata):
                olaylar.append((t, ip, k, "basarisiz", "normal", 0))
                t += sn(rnd.randint(5, 40))
            olaylar.append((t, ip, k, "basarili", "normal", 0))

for _ in range(N_BIREYSEL):
    normal_uret(ip_uret(), [rnd.choice(NORMAL_ADLAR)])
for _ in range(N_OFIS):
    normal_uret(ip_uret(), rnd.sample(NORMAL_ADLAR, 6))

# 1b) Şifresini unutan / hesabı kilitlenen normal kullanıcı: uzun süre başarısız, saldırı DEĞİL
for _ in range(N_KILITLI):
    ip, k, t = ip_uret(), rnd.choice(NORMAL_ADLAR), rastgele_an()
    for _ in range(rnd.randint(4, 15)):
        olaylar.append((t, ip, k, "basarisiz", "normal", 0))
        t += sn(rnd.randint(20, 300))
    if rnd.random() < 0.5:
        olaylar.append((t + timedelta(minutes=rnd.randint(5, 60)), ip, k, "basarili", "normal", 0))

# 2) Yoğun: çoğu IP birkaç deneme yapıp gider, azı binlerce deneme yapar (gerçek dağılıma benzer)
for _ in range(N_YOGUN):
    ip, t = ip_uret(), rastgele_an()
    hesap = rnd.choice(["root"] * 8 + ["admin", "test"])
    for _ in range(logu(3, 2000)):
        olaylar.append((t, ip, hesap, "basarisiz", "yogun", 1))
        t += sn(rnd.randint(1, 15))
    basari_ekle(ip, hesap, t, "yogun")

# 3) Zamana yayılmış: denemeler arası 10 dakika - 10 saat
for _ in range(N_YAYILMIS):
    ip, t = ip_uret(), rastgele_an()
    hesap = rnd.choice(["root", "admin"])
    aralik = logu(600, 36000)
    for _ in range(rnd.randint(6, 60)):
        olaylar.append((t, ip, hesap, "basarisiz", "yayilmis", 1))
        t += sn(int(aralik * rnd.uniform(0.5, 1.5)))
    basari_ekle(ip, hesap, t, "yayilmis")

# 4) Çok hesaba dağılım: 2-54 hesap (çoğu az), her hesaba 1-3 deneme
for _ in range(N_COKHESAP):
    ip, t = ip_uret(), rastgele_an()
    son = "root"
    for hesap in rnd.sample(HESAPLAR, max(2, min(54, logu(2, 54)))):
        for _ in range(rnd.randint(1, 3)):
            olaylar.append((t, ip, hesap, "basarisiz", "cok_hesap", 1))
            t += sn(rnd.randint(5, 60))
        son = hesap
    basari_ekle(ip, son, t, "cok_hesap")

# 5) Karma: ortak çıkışlı bir IP'de normal kullanıcılar çalışırken aynı IP'den saldırı da gelir.
#    Normal olayların etiketi 0, saldırı olaylarının etiketi 1 kalır; senaryo adı hepsinde "karma"dır.
def karma_uret(ip):
    ilk = len(olaylar)
    normal_uret(ip, rnd.sample(NORMAL_ADLAR, rnd.randint(4, 8)))
    for i in range(ilk, len(olaylar)):
        z, ip_, k, s, _, e = olaylar[i]
        olaylar[i] = (z, ip_, k, s, "karma", e)
    t, tur = rastgele_an(), rnd.choice(["yogun", "yayilmis", "cok_hesap"])
    if tur == "yogun":
        hesaplar, bekle = [rnd.choice(["root", "admin"])] * logu(5, 300), lambda: rnd.randint(1, 15)
    elif tur == "yayilmis":
        aralik = logu(600, 14400)
        hesaplar, bekle = [rnd.choice(["root", "admin"])] * rnd.randint(6, 40), lambda: int(aralik * rnd.uniform(0.5, 1.5))
    else:
        hesaplar, bekle = rnd.sample(HESAPLAR, rnd.randint(4, 40)), lambda: rnd.randint(5, 60)
    for hesap in hesaplar:
        olaylar.append((t, ip, hesap, "basarisiz", "karma", 1))
        t += sn(bekle())
    basari_ekle(ip, hesaplar[-1], t, "karma")

for _ in range(N_KARMA):
    karma_uret(ip_uret())

olaylar = [o for o in olaylar if o[0] < BASLA + timedelta(hours=SURE_SAAT + 6)]
olaylar.sort(key=lambda o: o[0])

with open("veri.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["zaman", "ip", "kullanici", "sonuc", "senaryo", "etiket"])
    for z, ip, k, s, sen, e in olaylar:
        w.writerow([z.strftime("%Y-%m-%d %H:%M:%S"), ip, k, s, sen, e])

print("Toplam olay:", len(olaylar))
print("Senaryo bazında olay sayısı:", dict(Counter(o[4] for o in olaylar)))
print("Farklı IP:", len({o[1] for o in olaylar}))
print("Saldırı IP sayısı:", len({o[1] for o in olaylar if o[5] == 1}))
print("Başarılı girişi olan saldırı IP sayısı:", len({o[1] for o in olaylar if o[5] == 1 and o[3] == "basarili"}))
print("veri.csv yazıldı.")
