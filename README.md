# Başarısız Oturum Açma Kayıtlarında Şüpheli Davranış Tespiti

SSH oturum açma kayıtlarında kaba kuvvet ve benzeri saldırıları bulmak için iki yöntemi karşılaştıran bir çalışma: **sabit eşik kuralı** ve **Random Forest** (Rastgele Orman) sınıflandırıcısı.

Proje, Ankara Üniversitesi Siber Güvenlik Meslek Yüksekokulu SGM261 dersi dönem projesidir ve aynı başlıklı TÜBİTAK 2209-A başvurusuna dayanır (başvuru değerlendirme aşamasındadır). Çalışma sürmektedir.

## Sorun

En yaygın yöntem, "kısa sürede çok sayıda başarısız giriş yapan IP şüphelidir" kuralıdır. Bu kural hızlı saldırıları yakalar. Denemelerini saatlere yayan saldırganı ise göremez. Bu projede, birden fazla davranış özelliğine birlikte bakan bir modelin bu açığı ne kadar kapattığı ölçülür.

## Sonuçlar

### Sentetik veri, 10 tekrar

Deney 10 farklı rastgele veriyle baştan tekrarlandı. Tablo, test kümelerindeki F1 ortalamasını gösterir. Sabit eşik, doğrulama kümesinde yanlış alarm oranı %5'i geçmeyecek şekilde seçilir.

| Pencere | Sabit eşik | Random Forest | Random Forest (en düşük – en yüksek) |
|---|---|---|---|
| 5 dk | 0,44 | **0,93** | 0,91 – 0,95 |
| 15 dk | 0,27 | **0,97** | 0,95 – 0,98 |
| 60 dk | 0,24 | **0,98** | 0,97 – 0,99 |

En büyük fark zamana yayılmış saldırıdadır. 15 dakikalık pencerede sabit eşik bu saldırı pencerelerinin hiçbirini yakalayamadı, Random Forest ortalama %99,6'sını yakaladı.

![Senaryolara göre duyarlılık](grafik_senaryo.png)

Grafik tek denemeye aittir (tohum 42). Bütün çıktılar: [`sonuclar.txt`](sonuclar.txt) ve [`coklu_deneme_ozet.txt`](coklu_deneme_ozet.txt)

### İlk sürümden bu yana ne değişti?

İlk sürüm yalnızca pencere içindeki altı özelliğe bakıyordu ve tek birine, başarısızlık oranına bağımlıydı. IP'nin son 24 saatini anlatan üç ve hesapları ayrı ayrı inceleyen iki özellik eklendi. Tabloda 10 tekrarın ortalama F1 değerleri var.

| Pencere | İlk sürüm (6 özellik) | Son sürüm (11 özellik) | Son sürüm, IP oranı olmadan | Son sürüm, iki oran da olmadan |
|---|---|---|---|---|
| 5 dk | 0,86 | **0,93** | 0,94 | 0,92 |
| 15 dk | 0,94 | **0,97** | 0,97 | 0,94 |
| 60 dk | 0,94 | **0,98** | 0,98 | 0,92 |

İlk sürümde başarısızlık oranı çıkarılınca 15 dakikalık pencerede ortalama F1 0,65'e iniyordu. Son sürümde 0,97'de kalıyor.

### Kontrollü SSH laboratuvarı

Yalnızca sentetik veriyle eğitilen model, gerçek bir OpenSSH sunucusunun ürettiği logda denendi. Yalıtılmış ortamda bir script 35 dakikada 1.380 normal ve saldırı girişi yaptı. Girişler gerçek saldırganlardan gelmedi.

| 5 dakikalık pencere | Sabit eşik (6+) | Random Forest | İlk sürüm (6 özellik) |
|---|---|---|---|
| F1 | 0,43 | **0,89** | 0,89 |
| Duyarlılık | 0,28 | 0,87 | **0,90** |
| Kesinlik | **0,94** | 0,91 | 0,87 |
| Yanlış alarm oranı | **0,006** | 0,030 | 0,048 |

Yeni özellikler bu logda F1'i artırmadı; yanlış alarmı azalttı, duyarlılığı biraz düşürdü. Bu özellikler, ilk sürümün laboratuvar sonucu görüldükten sonra eklendi. Bu yüzden laboratuvar, son sürüm için tümüyle bağımsız bir test sayılmaz.

Ayrıntılar: [`lab_sonuc.txt`](lab_sonuc.txt)

## Sınırlılıklar

- Model yalnızca sentetik veriyle eğitildi. Gerçek saldırılardaki başarısı ölçülmedi, daha düşük çıkabilir.
- Model hâlâ kısmen başarısızlık oranlarına dayanır. IP ve hesap bazlı iki oran birlikte çıkarılınca 60 dakikalık pencerede F1 0,98'den 0,92'ye iner.
- Laboratuvarda en zor senaryo, normal ve saldırı girişlerinin aynı IP'den geldiği karma durumdu. Karma saldırı pencerelerinin %74'ü yakalandı.
- Şifresini bir kez yanlış yazıp vazgeçen kullanıcılar yanlış alarma yol açabilir.
- Laboratuvar testi kısadır ve yalnızca 5 dakikalık pencereyi kapsar. 35 dakika sürdüğü için 24 saatlik geçmiş özellikleri burada tam sınanmadı.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `log_analiz.py` | OpenSSH logunu ayrıştırır, en çok denenen hesapları ve en aktif IP'leri listeler |
| `log_esik.py` | Gerçek loga eşik kuralını uygular (10 dakikada 5+ başarısız giriş) |
| `gercek_dagilim.py` | Gerçek logdaki saldırgan davranışının dağılımını çıkarır |
| `on_isleme.py` | Gerçek logu sıralar, tekrarları denetler, IP ve hesapları takma ada çevirir |
| `veri_uret.py` | Beş senaryolu, etiketli sentetik veri üretir |
| `ozellik_cikar.py` | Olayları zaman pencerelerine böler ve 11 özelliği hesaplar |
| `bol_ve_esik.py` | Veriyi IP bazında %60/%20/%20 böler, eşik yöntemini değerlendirir |
| `rastgele_orman.py` | Random Forest modelini eğitir ve eşik yöntemiyle karşılaştırır |
| `sonuclari_topla.py` | 5, 15 ve 60 dakikalık pencereleri çalıştırır, sonuçları `sonuclar.txt` ve `deney_*.json` dosyalarına yazar |
| `coklu_deneme.py` | Deneyi 10 farklı veriyle tekrarlar |
| `grafikler.py` | Sonuç grafiklerini çizer |
| `lab_calistir.py` | Yerel SSH sunucusunda laboratuvar girişlerini yapar (Linux, root ve `paramiko` gerekir; yalnızca yalıtılmış ortam için) |
| `lab_test.py` | Modeli laboratuvar logunda dener |

## Çalıştırma

Python 3.8 veya üzeri gerekir.

```bash
pip install -r requirements.txt

python veri_uret.py
python sonuclari_topla.py
python grafikler.py
python lab_test.py
```

`python coklu_deneme.py` isteğe bağlıdır ve uzun sürer.

Gerçek log analizi için [LogHub OpenSSH](https://github.com/logpai/loghub/tree/master/OpenSSH) sayfasından `OpenSSH_2k.log` örneğini indirip bu klasöre koyun:

```bash
python log_analiz.py OpenSSH_2k.log
python log_esik.py OpenSSH_2k.log
python on_isleme.py OpenSSH_2k.log
```

Tam log dosyası (yaklaşık 655 bin satır) boyutu nedeniyle bu depoya eklenmemiştir.

## Yöntem

**Senaryolar:** normal kullanım, yoğun saldırı, zamana yayılmış saldırı, çok hesaba dağılmış saldırı ve karma (aynı IP'den hem normal hem saldırı girişi).

**Özellikler (11):**

- Pencere içi: başarısız giriş sayısı, dakikadaki yoğunluk, denenen hesap sayısı, denemeler arası ortalama ve en kısa süre, başarısızlık oranı
- IP'nin son 24 saati: başarısız giriş sayısı, yalnızca hatalı giriş içeren pencere sayısı, başarılı giriş sayısı
- Hesap bazlı: hesaplar arasındaki en yüksek başarısızlık oranı ve en uzun art arda hata serisi

Geçmiş özellikleri yalnızca pencereden önceki olaylardan hesaplanır. IP adresi ve kullanıcı adı modele verilmez.

**Veri sızıntısına karşı:** Bir IP'nin bütün pencereleri aynı kümede tutulur. Eşik ve model ayarları yalnızca doğrulama kümesiyle seçilir, test kümesi sadece son değerlendirmede kullanılır.

## Kaynak

Gerçek log verisi LogHub koleksiyonundandır: Jieming Zhu, Shilin He, Pinjia He, Jinyang Liu, Michael R. Lyu. *Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics.* ISSRE, 2023.

Kodun, laboratuvar testinin ve dokümantasyonun hazırlanmasında üretken yapay zekâ (Claude) desteğinden yararlanılmıştır.

## Geliştiren

Burak Gündoğmuş
