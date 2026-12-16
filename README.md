# Başarısız Oturum Açma Kayıtlarında Şüpheli Davranış Tespiti

SSH oturum açma kayıtlarında kaba kuvvet ve benzeri saldırıları bulmak için iki yöntemi karşılaştıran bir çalışma: **sabit eşik kuralı** ve **Random Forest** (Rastgele Orman) sınıflandırıcısı.

Proje, Ankara Üniversitesi Siber Güvenlik Meslek Yüksekokulu SGM261 dersi dönem projesidir ve aynı başlıklı TÜBİTAK 2209-A başvurusuna dayanır (başvuru değerlendirme aşamasındadır). Çalışma sürmektedir.

## Sorun

En yaygın yöntem, "kısa sürede çok sayıda başarısız giriş yapan IP şüphelidir" kuralıdır. Bu kural hızlı saldırıları yakalar. Denemelerini saatlere yayan ya da çok sayıda hesaba dağıtan saldırganları ise kaçırabilir. Bu projede, birden fazla davranış özelliğini birlikte değerlendiren bir modelin bu açığı ne kadar kapattığı ölçülür.

## Sonuçlar

Aşağıdaki değerler **sentetik veriden ayrılan test kümesine** aittir. Sabit eşik, doğrulama kümesinde yanlış alarm oranı %5'i geçmeyecek şekilde seçilmiştir.

| Pencere | Yöntem | Kesinlik | Duyarlılık | F1 | Yanlış alarm |
|---|---|---|---|---|---|
| 5 dk | Sabit eşik (6+) | 1.00 | 0.19 | 0.32 | 0.00 |
| 5 dk | Random Forest | 0.77 | 0.99 | **0.87** | 0.04 |
| 15 dk | Sabit eşik (7+) | 0.86 | 0.11 | 0.19 | 0.00 |
| 15 dk | Random Forest | 0.93 | 1.00 | **0.96** | 0.01 |
| 60 dk | Sabit eşik (10+) | 0.70 | 0.09 | 0.15 | 0.00 |
| 60 dk | Random Forest | 0.95 | 0.99 | **0.97** | 0.00 |

- Sabit eşik, zamana yayılmış saldırı pencerelerinin hiçbirini yakalayamadı. Random Forest üç pencere boyunda da tamamını yakaladı.
- Modelin en çok dayandığı özellik başarısızlık oranıdır. Bu özellik çıkarıldığında F1 değeri 0.61–0.67 aralığına düşer.

Tüm çıktı: [`sonuclar.txt`](sonuclar.txt)

## Sınırlılıklar

- Model **yalnızca sentetik veriyle** eğitildi ve test edildi. Gerçek log etiketsiz olduğu için modelin gerçek ortamdaki başarısı ölçülmedi.
- Sentetik veride normal kullanıcılar çoğunlukla sonunda başarılı giriş yapar. Başarısızlık oranının bu kadar belirleyici olmasında bunun payı olabilir, gerçek veride sonuçlar daha düşük çıkabilir.
- Sonuçlar tek bir rastgele tohumla (42) alınmıştır.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `log_analiz.py` | OpenSSH logunu ayrıştırır, en çok denenen hesapları ve en aktif IP'leri listeler |
| `log_esik.py` | Gerçek loga eşik kuralını uygular (10 dakikada 5+ başarısız giriş) |
| `gercek_dagilim.py` | Gerçek logdaki saldırgan davranışının dağılımını çıkarır |
| `veri_uret.py` | Bu dağılımlara yaklaştırılmış, etiketli sentetik veri üretir |
| `ozellik_cikar.py` | Olayları zaman pencerelerine böler ve özellikleri hesaplar |
| `bol_ve_esik.py` | Veriyi IP bazında %60/%20/%20 böler, eşik yöntemini değerlendirir |
| `rastgele_orman.py` | Random Forest modelini eğitir ve eşik yöntemiyle karşılaştırır |
| `sonuclari_topla.py` | 5, 15 ve 60 dakikalık pencereleri çalıştırıp sonuçları `sonuclar.txt` dosyasına yazar |

## Çalıştırma

Python 3.8 veya üzeri gerekir.

```bash
pip install -r requirements.txt

python veri_uret.py
python sonuclari_topla.py
```

Gerçek log analizi için [LogHub OpenSSH](https://github.com/logpai/loghub/tree/master/OpenSSH) sayfasından `OpenSSH_2k.log` örneğini indirip bu klasöre koyun:

```bash
python log_analiz.py OpenSSH_2k.log
python log_esik.py OpenSSH_2k.log
python gercek_dagilim.py OpenSSH_2k.log
```

Tam log dosyası (yaklaşık 655 bin satır) boyutu nedeniyle bu depoya eklenmemiştir. LogHub sayfasındaki bağlantıdan indirilebilir.

## Yöntem

**Saldırı senaryoları:** yoğun (kısa sürede çok deneme), zamana yayılmış (denemeler arası 10 dakika ile 10 saat) ve çok hesaba dağılmış. Normal trafikte ortak çıkışlı ofis IP'leri ve şifresini unutup uzun süre hata yapan kullanıcılar gibi zor örnekler de vardır.

**Özellikler:** başarısız giriş sayısı, dakikadaki yoğunluk, denenen hesap sayısı, denemeler arası ortalama ve en kısa süre, başarısızlık oranı.

**Veri sızıntısına karşı:** Bir IP'nin bütün pencereleri aynı kümede tutulur. Eşik ve model ayarları yalnızca doğrulama kümesiyle seçilir, test kümesi sadece son değerlendirmede kullanılır.

## Kaynak

Gerçek log verisi LogHub koleksiyonundandır: Jieming Zhu, Shilin He, Pinjia He, Jinyang Liu, Michael R. Lyu. *Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics.* ISSRE, 2023.

Kodun ve dokümantasyonun hazırlanmasında üretken yapay zekâ (Claude) desteğinden yararlanılmıştır.

## Geliştiren

Burak Gündoğmuş
