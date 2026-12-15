# Hash Lab: Parola Hashleme Algoritmalarının GPU Saldırılarına Dayanıklılığı

CENG374 Introduction to Computer Security dersi için hazırlanan proje.

**Araştırma sorusu:** Bir veritabanı sızdığında hangi parola saklama yöntemi kullanıcıları gerçekten korur?
Aynı sahte kullanıcı veritabanını 10 farklı yöntemle hashleyip, tüketici sınıfı bir laptop GPU'su
(RTX 5050) ile **aynı saldırıyı aynı süre boyunca** uyguluyoruz ve sonuçları karşılaştırıyoruz.

> **Etik not:** Tüm parolalar ve hash'ler bu proje için yerel olarak üretilmiştir. Hiçbir gerçek
> sistem ya da gerçek kişiye ait hash kullanılmaz. `rockyou.txt` yalnızca saldırgan sözlüğü olarak,
> literatürde yaygın kullanılan şekilde kullanılır.

## Deneyler

| # | Deney | Ne gösteriyor | Çıktı |
|---|---|---|---|
| 1 | Hız ölçümü | MD5 ile bcrypt/Argon2 arasında milyon kat fark var | `fig1_hiz.png` |
| 2 | Gerçekçi saldırı | Sözlük → kural → hibrit → maske zinciriyle 200 kullanıcının kaçı düşüyor | `fig2_kirma_egrisi.png`, `fig3_kategori.png` |
| 3 | Anahtar uzayı | Uzunluk ve karakter seti kırma süresini nasıl etkiliyor | `fig4_kirma_suresi.png` |
| 4 | Maliyet parametresi | bcrypt cost +1 → saldırgan 2 kat yavaşlıyor | `fig5_bcrypt_cost.png` |
| 5 | Tuz (salt) | Aynı parola = aynı hash sorunu ve tuzun etkisi | `fig6_tuz.png` |

Test edilen yöntemler: MD5, SHA-1, NTLM, SHA-256, SHA-512, SHA-256+salt, PBKDF2-SHA256 (10k iterasyon),
bcrypt (cost 10), scrypt (N=2^14), Argon2id (64 MiB, t=3).

Kullanıcı parolaları 5 kategoriden seçilir: `yaygin` (123456, galatasaray1905), `kelime+sayi` (ahmet07, Ankara1),
`kisa_rastgele` (6 karakter a-z0-9), `orta_rastgele` (8 karakter harf+rakam), `guclu` (14+ karakter, tüm klavye).

## Kurulum (Windows)

1. **NVIDIA sürücüsü** güncel olsun (GeForce/Studio driver). Hashcat CUDA'yı sürücü üzerinden kullanır.
2. **Hashcat**'i https://hashcat.net/hashcat/ adresinden indir (7.x veya daha yeni olmalı, Argon2 desteği için),
   örneğin `C:\tools\hashcat` klasörüne aç. Test et:
   ```
   C:\tools\hashcat\hashcat.exe -I
   ```
   Çıktıda RTX 5050'yi görmelisin.
3. **Python 3.10+** ve paketler:
   ```
   pip install -r requirements.txt
   ```
4. **Sözlük:** `rockyou.txt` dosyasını `wordlists/` klasörüne koy. Kali'de `/usr/share/wordlists/rockyou.txt.gz`
   konumunda bulunur. Yoksa SecLists deposundaki `Passwords/Leaked-Databases/rockyou.txt.tar.gz` dosyasını kullanabilirsin.
   rockyou yoksa scriptler küçük demo sözlükle çalışır ama sonuçlar zayıf olur.
5. Hashcat yolunu tanıt:
   ```
   set HASHCAT=C:\tools\hashcat\hashcat.exe
   ```

> Laptop ipucu: Şarja tak, Monster Control Center'da performans modunu seç. Aksi halde GPU kısılır ve
> sonuçlar dalgalanır. Ölçüm sırasında oyun ya da video açma.

## Çalıştırma

```
python 01_generate.py                 # 200 kullanıcı + 10 algoritma (~1 dk)
python 02_benchmark.py                # Deney 1 + 4: hız ölçümleri (~15 dk)
python 03_crack.py                    # Deney 2: saldırı, faz başına 120 sn (~45-60 dk)
python 04_analyze.py                  # grafikler + results/summary.md
```

Hızlı deneme için: `python 03_crack.py --algos md5,sha256s,bcrypt --runtime 30`.
GPU'yu daha agresif kullanmak için `--extra "-w 3"` ekleyebilirsin (ekran takılabilir).

## Saldırı zinciri (Deney 2)

Her algoritmaya aynı sırayla ve her faz için aynı süre bütçesiyle uygulanır:

1. **F1 sözlük:** rockyou + Türkçe yaygın parolalar listesi
2. **F2 sözlük + kural:** `best66.rule` (eski sürümlerde `best64.rule`; büyük harf, sona rakam ekleme, ters çevirme...)
3. **F3 hibrit:** sözlük kelimesi + 1-4 rakam (`galatasaray` + `1905`)
4. **F4 maske:** 6 karakterlik tüm `[a-z0-9]` kombinasyonları (2,2 milyar aday)

## Çıktılar

- `results/benchmark.csv`, `results/bcrypt_cost.csv`: hız ölçümleri
- `results/crack_<algo>.json`: her kullanıcının hangi saniyede kırıldığı
- `results/summary.md`: sunuma girecek tablolar
- `figures/*.png`: sunum grafikleri

## Notlar ve sınırlılıklar

- `hashcat -b` her algoritmayı **kendi varsayılan parametreleriyle** ölçer (ör. bcrypt cost 5).
  Analizde bizim parametrelerimizle üretilmiş dosyalar üzerinde yapılan "gerçek dosya" ölçümü kullanılır.
- Fig. 4'teki süreler tek GPU ve tek hash içindir. Saldırganın 100 GPU'su varsa süre 100'e bölünür.
  Asıl fark algoritmalar arasındaki oranlardır.
- Kullanıcı parolaları gerçek dağılımı birebir yansıtmaz. Kategoriler bilinçli olarak dengeli seçilmiştir.
