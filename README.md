# Password-Hashing GPU Benchmark

A reproducible laboratory that measures how much protection common password-storage
schemes actually provide against an offline GPU attacker. It generates a synthetic
database of 200 users across five password-strength categories, stores every password
under ten schemes (MD5, SHA-1, NTLM, SHA-256, SHA-512, salted SHA-256, PBKDF2-HMAC-SHA256,
bcrypt, scrypt, Argon2id), and runs an identical four-stage attack (dictionary → rules →
hybrid → mask) against each with [hashcat](https://hashcat.net/hashcat/).

Companion artifact for a CENG374 (Introduction to Computer Security, Gazi University)
book chapter.

> **Ethics.** Every hash and password here is generated locally for the experiment. No
> real credential and no real system is ever accessed. `rockyou.txt` is used only as the
> standard attacker dictionary. This is a defensive measurement tool.

## Headline results (single NVIDIA RTX 5050 Laptop GPU, hashcat 8.1.0)

| Scheme | Attacker throughput (cand/s) | Users cracked (of 200) |
|---|---:|---:|
| NTLM | 11,695,306,448 | 74% |
| MD5 | 9,736,768,231 | 74% |
| SHA-256 | 2,408,435,743 | 74% |
| PBKDF2-HMAC-SHA256 (10k) | 139,345 | 32% |
| scrypt (N=2^14) | 6,538 | 35% |
| bcrypt (cost 10) | 1,062 | 9% |
| Argon2id (64 MiB, t=3) | 489 | 26% |

The fast hashes crack weak-to-moderate passwords almost instantly; the memory-hard KDFs
confine the attacker to a fraction of the weakest category. Salting multiplies attacker
work by the number of distinct salts, and each +1 bcrypt cost halves throughput.

## Requirements

- Python 3.10+ (`pip install -r requirements.txt`)
- [hashcat](https://hashcat.net/hashcat/) 7.0+ (Argon2id needs mode 34000); a CUDA/OpenCL GPU
- `rockyou.txt` placed in `wordlists/` (not shipped — see SecLists, *Passwords/Leaked-Databases*)

## Usage

```bash
python 01_generate.py                 # 200 users + 10 hash files
python 02_benchmark.py --extra "-d 1" # throughput per scheme (-d 1 = NVIDIA GPU only)
python 03_crack.py     --extra "-d 1" # staged attack, equal time budget per stage
python 04_analyze.py                  # figures + results/summary.md
```

Pin the GPU with `--extra "-d 1"` so an integrated GPU does not skew timing. On Windows,
set the hashcat path first, e.g. `set HASHCAT=C:\tools\hashcat\hashcat.exe`.

## Outputs

- `results/benchmark.csv`, `results/bcrypt_cost.csv` — throughput
- `results/crack_<scheme>.json` — per-user crack times
- `results/summary.md` — summary tables
- `figures/*.png` — charts

## Layout

`01_generate.py` build the DB · `02_benchmark.py` measure speed · `03_crack.py` run the
attack · `04_analyze.py` make figures · `config.py` parameters · `hashformats.py` hash formats.

## License

MIT — see `LICENSE`.

---

# Parola Hashleme GPU Kıyaslaması (Türkçe)

Yaygın parola saklama yöntemlerinin, bir veritabanı sızdığında saldırganın GPU'suna karşı
kullanıcıyı gerçekte ne kadar koruduğunu ölçen, yeniden üretilebilir bir laboratuvar. Beş
güç kategorisinde 200 sahte kullanıcıdan oluşan bir veritabanı üretir, her parolayı on
yöntemle (MD5, SHA-1, NTLM, SHA-256, SHA-512, tuzlu SHA-256, PBKDF2-HMAC-SHA256, bcrypt,
scrypt, Argon2id) hashler ve her birine [hashcat](https://hashcat.net/hashcat/) ile aynı
dört aşamalı saldırıyı (sözlük → kural → hibrit → maske) uygular.

CENG374 (Bilgisayar Güvenliğine Giriş, Gazi Üniversitesi) kitap bölümünün ek materyalidir.

> **Etik.** Buradaki bütün hash ve parolalar deney için yerel olarak üretilmiştir. Hiçbir
> gerçek kimlik bilgisine veya gerçek sisteme erişilmez. `rockyou.txt` yalnızca standart
> saldırgan sözlüğü olarak kullanılır. Bu bir savunma amaçlı ölçüm aracıdır.

## Öne çıkan sonuçlar (tek NVIDIA RTX 5050 Laptop GPU, hashcat 8.1.0)

| Yöntem | Saldırgan hızı (deneme/sn) | Kırılan kullanıcı (200 üzerinden) |
|---|---:|---:|
| NTLM | 11,695,306,448 | %74 |
| MD5 | 9,736,768,231 | %74 |
| SHA-256 | 2,408,435,743 | %74 |
| PBKDF2-HMAC-SHA256 (10k) | 139,345 | %32 |
| scrypt (N=2^14) | 6,538 | %35 |
| bcrypt (cost 10) | 1,062 | %9 |
| Argon2id (64 MiB, t=3) | 489 | %26 |

Hızlı hash'ler zayıf-orta parolaları neredeyse anında kırar; bellek-zorlu KDF'ler saldırganı
en zayıf kategorinin bir kısmıyla sınırlar. Tuz, saldırganın işini farklı tuz sayısı kadar
çoğaltır; bcrypt cost her +1 artışında hız yarıya iner.

> Not: Yavaş KDF'ler arasındaki %9–35 farkı bir güvenlik sıralaması değildir. Bu süre
> bütçesinde her biri sözlüğün yalnızca birkaç yüz kelimesine ulaşır; asıl güvenlik ölçütü
> tahmin başına maliyettir (hız tablosu).

## Gereksinimler

- Python 3.10+ (`pip install -r requirements.txt`)
- [hashcat](https://hashcat.net/hashcat/) 7.0+ (Argon2id için mod 34000 gerekir); CUDA/OpenCL GPU
- `rockyou.txt` dosyası `wordlists/` klasörüne konmalı (depoda yok — SecLists, *Passwords/Leaked-Databases*)

## Kullanım

```bash
python 01_generate.py                 # 200 kullanıcı + 10 hash dosyası
python 02_benchmark.py --extra "-d 1" # yöntem başına hız (-d 1 = yalnızca NVIDIA GPU)
python 03_crack.py     --extra "-d 1" # aşamalı saldırı, aşama başına eşit süre
python 04_analyze.py                  # grafikler + results/summary.md
```

GPU'yu `--extra "-d 1"` ile sabitle ki tümleşik GPU ölçümü bozmasın. Windows'ta önce hashcat
yolunu ver, ör. `set HASHCAT=C:\tools\hashcat\hashcat.exe`.

## Çıktılar

- `results/benchmark.csv`, `results/bcrypt_cost.csv` — hız
- `results/crack_<yöntem>.json` — kullanıcı başına kırılma süreleri
- `results/summary.md` — özet tablolar
- `figures/*.png` — grafikler

## Dosya düzeni

`01_generate.py` veritabanı · `02_benchmark.py` hız ölçümü · `03_crack.py` saldırı ·
`04_analyze.py` grafikler · `config.py` parametreler · `hashformats.py` hash formatları.

## Lisans

MIT — `LICENSE` dosyasına bakın.
